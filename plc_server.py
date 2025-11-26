"""
PLC从站服务器模块
使用snap7实现西门子PLC从站仿真
"""
import snap7
import struct
import threading
import time
import ctypes
from typing import Dict, Any, Optional
from address_parser import AddressParser


class PLCServer:
    """PLC从站服务器"""
    
    def __init__(self, port: int = 102, rack: int = 0, slot: int = 1):
        self.port = port
        self.rack = rack
        self.slot = slot
        self.server = None
        self.running = False
        self.server_thread = None
        
        # 数据存储：{块号: {字节地址: 字节值}}
        self.data_blocks: Dict[int, Dict[int, int]] = {}
        
        # 地址配置：{地址字符串: 配置信息}
        self.address_configs: Dict[str, Dict[str, Any]] = {}
        
        # 定时任务线程
        self.timer_thread = None
        self.timer_running = False
        
        # 值改变回调函数（用于通知GUI刷新）
        self.on_value_changed_callback = None
    
    def start(self) -> bool:
        """启动服务器"""
        if self.running:
            return False
        
        try:
            self.server = snap7.server.Server()
            
            # 注册回调函数（必须在启动前注册）
            # snap7 server使用事件机制和register_area来处理数据
            callback_registered = False
            try:
                # 注册事件回调
                if hasattr(self.server, 'set_events_callback'):
                    try:
                        self.server.set_events_callback(self._event_callback)
                        print("成功注册事件回调函数")
                    except Exception as e:
                        print(f"注册events回调失败: {e}")
                
                # 尝试直接设置_read_callback属性（某些版本可能需要这样）
                if hasattr(self.server, '_read_callback'):
                    try:
                        # 直接设置内部回调属性
                        self.server._read_callback = self._read_callback
                        callback_registered = True
                        print("成功设置_read_callback属性")
                    except Exception as e:
                        print(f"设置_read_callback失败: {e}")
                
                # 注册读取事件回调（这是snap7的正确方法）
                if hasattr(self.server, 'set_read_events_callback'):
                    try:
                        self.server.set_read_events_callback(self._read_events_callback)
                        callback_registered = True
                        print("成功注册读取事件回调函数")
                    except Exception as e:
                        print(f"注册读取事件回调失败: {e}")
                
                # 注册写入回调（用于处理主站写入）
                if hasattr(self.server, '_write_callback'):
                    try:
                        self.server._write_callback = self._write_callback
                        print("成功设置_write_callback属性")
                    except Exception as e:
                        print(f"设置_write_callback失败: {e}")
                
                # 尝试注册写入事件回调（如果存在）
                if hasattr(self.server, 'set_write_events_callback'):
                    try:
                        self.server.set_write_events_callback(self._write_events_callback)
                        print("成功注册写入事件回调函数")
                    except Exception as e:
                        print(f"注册写入事件回调失败: {e}")
                
                # 在启动前注册数据块（这是关键！必须在启动前注册）
                print("尝试使用register_area注册数据块（启动前）...")
                for block_num in list(self.data_blocks.keys()):
                    if self._register_db_area_simple(block_num):
                        callback_registered = True
                        print(f"✓ DB{block_num}已成功注册，服务器启动后即可访问")
                        # 注册后，确保数据已同步到注册的数组
                        self._sync_data_to_registered_array(block_num)
                
                # 注意：register_area在某些版本可能不可用
                # 如果注册失败，将完全依赖回调函数处理数据
                # 尝试注册数据块（在启动前注册）
                # for block_num in list(self.data_blocks.keys()):
                #     self._register_db_area_ctypes(block_num)
                
            except Exception as e:
                print(f"注册回调函数时发生异常: {e}")
                import traceback
                traceback.print_exc()
            
            # 启动服务器（兼容不同版本的snap7 API）
            try:
                # 尝试使用start_to方法（旧版本API）
                if hasattr(self.server, 'start_to'):
                    self.server.start_to('0.0.0.0', self.port)
                # 尝试使用start方法带tcpport参数（新版本API）
                elif hasattr(self.server, 'start'):
                    try:
                        self.server.start(tcpport=self.port)
                    except TypeError:
                        # 如果start()不接受参数，尝试无参数调用
                        self.server.start()
                else:
                    raise AttributeError("Server对象没有start或start_to方法")
            except Exception as e:
                raise Exception(f"启动服务器失败，请检查snap7版本: {e}")
            
            self.running = True
            
            # 注意：数据块已经在启动前注册成功，不需要再次注册
            # 如果启动后再次注册会报错："Cannot register area since already exists"
            print(f"服务器已启动，已注册的数据块: {list(self.data_blocks.keys())}")
            
            # 启动服务器线程
            self.server_thread = threading.Thread(target=self._server_loop, daemon=True)
            self.server_thread.start()
            
            # 启动定时任务线程
            self.timer_running = True
            self.timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
            self.timer_thread.start()
            
            return True
        except Exception as e:
            print(f"启动服务器失败: {e}")
            return False
    
    def stop(self):
        """停止服务器"""
        self.running = False
        self.timer_running = False
        
        if self.server:
            try:
                self.server.stop()
            except:
                pass
            self.server = None
    
    def _server_loop(self):
        """服务器主循环"""
        while self.running:
            try:
                time.sleep(0.1)
            except:
                break
    
    def _timer_loop(self):
        """定时任务循环"""
        while self.timer_running:
            try:
                current_time = time.time()
                
                for address, config in self.address_configs.items():
                    # 自动写入
                    if config.get('auto_write', False):
                        interval = config.get('write_interval', 0)
                        last_time = config.get('last_write_time')
                        
                        if interval > 0 and (last_time is None or 
                                           current_time - last_time >= interval):
                            write_value = config.get('write_value')
                            if write_value is not None:
                                self.write_address(address, write_value)
                                config['last_write_time'] = current_time
                    
                    # 自动清零
                    if config.get('auto_clear', False):
                        interval = config.get('clear_interval', 0)
                        last_time = config.get('last_clear_time')
                        
                        if interval > 0 and (last_time is None or 
                                           current_time - last_time >= interval):
                            self.write_address(address, 0)
                            config['last_clear_time'] = current_time
                
                time.sleep(0.1)
            except Exception as e:
                print(f"定时任务错误: {e}")
    
    def add_address(self, address: str, initial_value: Any = 0, config: Dict[str, Any] = None):
        """添加地址并设置初始值"""
        parsed = AddressParser.parse(address)
        if not parsed:
            raise ValueError(f"无效的地址格式: {address}")
        
        block_num, start_addr, data_type, data_length = parsed
        
        # 初始化数据块
        if block_num not in self.data_blocks:
            self.data_blocks[block_num] = {}
        
        # 写入初始值
        self.write_address(address, initial_value)
        
        # 注意：数据块不需要预先注册
        # snap7 server会通过回调函数自动处理数据块的创建和访问
        
        # 保存配置
        if config:
            self.address_configs[address] = config.copy()
    
    def write_address(self, address: str, value: Any) -> bool:
        """写入地址值"""
        parsed = AddressParser.parse(address)
        if not parsed:
            return False
        
        block_num, start_addr, data_type, data_length = parsed
        
        # 初始化数据块
        if block_num not in self.data_blocks:
            self.data_blocks[block_num] = {}
        
        # 直接使用地址，不进行字节地址转换
        # 主站请求的地址就是字节地址
        byte_addr = start_addr  # 直接使用，不转换
        bytes_data = self._value_to_bytes(value, data_type, data_length)
        
        # 写入数据块
        for i, byte_val in enumerate(bytes_data):
            self.data_blocks[block_num][byte_addr + i] = byte_val
        
        # 更新snap7服务器数据（同步到已注册的数组）
        self._update_server_data(block_num, byte_addr, bytes_data)
        
        print(f"[写入] {address} 字节地址{byte_addr} 值{value} 数据{bytes_data.hex()}")
        
        # 通知值改变（用于刷新GUI）
        if self.on_value_changed_callback:
            try:
                self.on_value_changed_callback(address)
            except Exception as e:
                print(f"值改变回调错误: {e}")
        
        return True
    
    def read_address(self, address: str) -> Optional[Any]:
        """读取地址值"""
        parsed = AddressParser.parse(address)
        if not parsed:
            return None
        
        block_num, start_addr, data_type, data_length = parsed
        
        # 直接使用地址，不进行字节地址转换
        # 主站请求的地址就是字节地址
        byte_addr = start_addr  # 直接使用，不转换
        
        # 优先从注册的数组中读取（如果已注册，这是最新数据，包括主站直接写入的数据）
        if hasattr(self, '_registered_arrays') and block_num in self._registered_arrays:
            c_array = self._registered_arrays[block_num]
            if isinstance(c_array, tuple):
                c_array = c_array[0]
            
            # 从注册的数组中读取
            if 0 <= byte_addr < len(c_array) and byte_addr + data_length <= len(c_array):
                bytes_data = bytes(c_array[byte_addr:byte_addr + data_length])
                value = self._bytes_to_value(bytes_data, data_type, data_length)
                # 同步到data_blocks（保持一致性）
                for i, byte_val in enumerate(bytes_data):
                    if block_num not in self.data_blocks:
                        self.data_blocks[block_num] = {}
                    self.data_blocks[block_num][byte_addr + i] = byte_val
                print(f"[读取] {address} 从注册数组读取: 字节地址{byte_addr} 值={value} 数据={bytes_data.hex()}")
                return value
        
        # 如果未注册或读取失败，从data_blocks读取
        if block_num not in self.data_blocks:
            print(f"[读取] {address} 数据块{block_num}不存在")
            return None
        
        # 读取字节
        bytes_data = []
        for i in range(data_length):
            byte_val = self.data_blocks[block_num].get(byte_addr + i, 0)
            bytes_data.append(byte_val)
        
        # 转换为bytes对象
        bytes_data = bytes(bytes_data)
        
        # 转换为值
        value = self._bytes_to_value(bytes_data, data_type, data_length)
        print(f"[读取] {address} 从data_blocks读取: 字节地址{byte_addr} 值={value} 数据={bytes_data.hex()}")
        return value
    
    def _value_to_bytes(self, value: Any, data_type: str, data_length: int) -> bytes:
        """将值转换为字节"""
        if data_type == 'X':  # 位
            return bytes([1 if value else 0])
        elif data_type == 'B':  # 字节
            return bytes([int(value) & 0xFF])
        elif data_type == 'W':  # 字
            return struct.pack('>H', int(value) & 0xFFFF)
        elif data_type == 'D':  # 双字/浮点数
            # 判断是整数还是浮点数
            if isinstance(value, float):
                # 浮点数使用IEEE 754单精度（4字节）
                return struct.pack('>f', float(value))
            else:
                # 整数使用无符号双字
                return struct.pack('>I', int(value) & 0xFFFFFFFF)
        elif data_type == 'S':  # 字符串
            # 字符串转换为字节，使用UTF-8编码
            # 西门子PLC字符串格式：前2字节是头部（最大长度、当前长度），然后是字符串内容
            # 如果data_length是总长度（包括头部），则字符串内容长度 = data_length - 2
            # 如果data_length是字符串内容长度，则需要添加2字节头部
            if isinstance(value, str):
                # 转换为UTF-8字节
                str_bytes = value.encode('utf-8')
                current_length = len(str_bytes)
                
                # 判断data_length是总长度还是内容长度
                # 如果data_length >= 2，且通常字符串长度配置会比较大（如20, 31等），
                # 我们假设data_length是总长度（包括头部）
                # 字符串内容最大长度 = data_length - 2
                max_content_length = data_length - 2
                
                # 限制当前长度不超过最大长度
                if current_length > max_content_length:
                    current_length = max_content_length
                    str_bytes = str_bytes[:max_content_length]
                
                # 构建字符串数据：2字节头部 + 字符串内容 + 填充0
                # 第1字节：最大长度（字符串内容的最大长度，不包括头部）
                # 第2字节：当前长度（字符串内容的实际长度）
                header = bytes([max_content_length, current_length])
                # 字符串内容，填充到最大长度
                content = str_bytes + bytes([0] * (max_content_length - current_length))
                return header + content
            else:
                # 如果值不是字符串，创建空的字符串结构
                max_content_length = data_length - 2
                header = bytes([max_content_length, 0])  # 最大长度，当前长度0
                content = bytes([0] * max_content_length)  # 全0内容
                return header + content
        else:
            return bytes([0] * data_length)
    
    def _bytes_to_value(self, bytes_data: bytes, data_type: str, data_length: int = None) -> Any:
        """将字节转换为值"""
        if data_type == 'X':  # 位
            return bool(bytes_data[0])
        elif data_type == 'B':  # 字节
            return int(bytes_data[0])
        elif data_type == 'W':  # 字
            return struct.unpack('>H', bytes_data)[0]
        elif data_type == 'D':  # 双字/浮点数
            # 尝试作为浮点数解析，如果失败则作为整数
            try:
                # 先尝试作为浮点数
                float_val = struct.unpack('>f', bytes_data)[0]
                # 检查是否是有效的浮点数（不是NaN或Inf）
                if not (float('inf') == float_val or float('-inf') == float_val or float('nan') == float_val):
                    # 检查是否看起来像整数（小数点后全为0）
                    if abs(float_val - int(float_val)) < 0.0001:
                        return int(float_val)
                    return float_val
            except:
                pass
            # 作为整数解析
            return struct.unpack('>I', bytes_data)[0]
        elif data_type == 'S':  # 字符串
            # 字符串从字节中提取，遇到0结束
            # 西门子PLC字符串格式：前2字节是头部（最大长度、当前长度），然后是字符串内容
            if data_length is None:
                data_length = len(bytes_data)
            
            # 检查是否有足够的字节（至少2字节头部）
            if len(bytes_data) < 2:
                return ""
            
            # 读取头部信息
            max_length = bytes_data[0]  # 第1字节：最大长度（字符串内容的最大长度）
            current_length = bytes_data[1]  # 第2字节：当前长度（字符串内容的实际长度）
            
            # 从第3字节（索引2）开始读取字符串内容
            # 实际读取长度应该是 current_length，但不超过可用数据
            if len(bytes_data) < 2 + current_length:
                # 如果数据不够，读取到可用数据的末尾
                str_bytes = bytes_data[2:]
            else:
                str_bytes = bytes_data[2:2 + current_length]
            
            # 找到第一个0的位置（字符串结束符，虽然理论上应该用current_length，但为了安全还是检查）
            end_pos = len(str_bytes)
            for i in range(len(str_bytes)):
                if str_bytes[i] == 0:
                    end_pos = i
                    break
            
            # 提取字符串部分（到第一个0或current_length）
            str_bytes = str_bytes[:end_pos]
            try:
                return str_bytes.decode('utf-8', errors='replace')
            except:
                return str_bytes.decode('latin-1', errors='replace')
        else:
            return 0
    
    def _read_callback(self, user_data, area_code, db_number, start, size):
        """
        读取回调函数
        
        参数说明（根据snap7文档）：
        - user_data: 用户数据（通常为None）
        - area_code: 区域代码 (0x84=DB, 0x81=Inputs, 0x82=Outputs, 0x83=Flags)
        - db_number: 数据块号
        - start: 起始字节地址
        - size: 读取的字节数
        
        返回: bytes对象，包含请求的数据
        """
        try:
            # 处理DB区域 (0x84 = 132 = DB area)
            # 注意：某些版本的snap7可能使用不同的area_code值
            if area_code in (0x84, 132, 4):  # DB area的多种可能值
                # 如果数据块不存在，立即创建它
                if db_number not in self.data_blocks:
                    self.data_blocks[db_number] = {}
                    print(f"[读取回调] 自动创建数据块 DB{db_number}")
                
                # 计算所需的数据块大小
                # snap7要求最小256字节，同时要能容纳请求的数据
                max_addr = max(self.data_blocks[db_number].keys()) if self.data_blocks[db_number] else 0
                required_size = max(256, max_addr + 1, start + size)
                
                # 创建字节数组并初始化为0
                block_data = bytearray(required_size)
                
                # 填充已有数据
                for addr, value in self.data_blocks[db_number].items():
                    if 0 <= addr < required_size:
                        block_data[addr] = value
                
                # 确保请求的范围有效
                if start + size > required_size:
                    print(f"[读取回调] 警告：请求超出数据块范围 (start={start}, size={size}, block_size={required_size})")
                    # 扩展数据块
                    block_data.extend([0] * (start + size - required_size))
                
                # 返回请求的数据段
                result = bytes(block_data[start:start + size])
                print(f"[读取回调] DB{db_number} 地址{start} 大小{size} 返回{len(result)}字节")
                return result
            else:
                # 其他区域（Inputs, Outputs, Flags）返回空数据
                print(f"[读取回调] 未知区域代码 {area_code} (期望0x84/132)，返回空数据")
                return bytes([0] * size)
        except Exception as e:
            print(f"[读取回调] 错误: {e}")
            import traceback
            traceback.print_exc()
            # 返回空数据而不是抛出异常
            return bytes([0] * size)
    
    def _write_callback(self, user_data, area_code, db_number, start, size, data):
        """
        写入回调函数
        
        参数说明：
        - user_data: 用户数据
        - area_code: 区域代码
        - db_number: 数据块号
        - start: 起始字节地址
        - size: 写入的字节数
        - data: 要写入的数据（bytes或bytearray）
        
        返回: CPU状态码 (S7CpuStatusRun 或 S7CpuStatusStop)
        """
        try:
            # 处理DB区域
            if area_code in (0x84, 132, 4):  # DB area
                # 如果数据块不存在，创建它
                if db_number not in self.data_blocks:
                    self.data_blocks[db_number] = {}
                    print(f"[写入回调] 自动创建数据块 DB{db_number}")
                
                # 写入数据
                data_bytes = bytes(data) if not isinstance(data, bytes) else data
                for i in range(min(size, len(data_bytes))):
                    self.data_blocks[db_number][start + i] = data_bytes[i]
                
                # 同步到已注册的数组
                if hasattr(self, '_registered_arrays') and db_number in self._registered_arrays:
                    c_array = self._registered_arrays[db_number]
                    if isinstance(c_array, tuple):
                        c_array = c_array[0]
                    for i in range(min(size, len(data_bytes))):
                        if 0 <= start + i < len(c_array):
                            c_array[start + i] = data_bytes[i]
                
                print(f"[写入回调] DB{db_number} 地址{start} 大小{size} 写入成功 数据={data_bytes.hex()}")
                
                # 查找对应的地址字符串并通知GUI刷新
                # 遍历所有配置的地址，找到匹配的地址
                matched_addresses = []
                for addr_str, addr_config in self.address_configs.items():
                    parsed = AddressParser.parse(addr_str)
                    if parsed:
                        block, addr_start, dtype, length = parsed
                        # 直接比较地址，不转换
                        # 检查地址范围是否重叠
                        addr_end = addr_start + length - 1
                        write_end = start + size - 1
                        if block == db_number and not (addr_end < start or addr_start > write_end):
                            # 地址范围有重叠，通知GUI刷新
                            matched_addresses.append(addr_str)
                
                # 通知所有匹配的地址刷新
                if matched_addresses and self.on_value_changed_callback:
                    for addr_str in matched_addresses:
                        try:
                            self.on_value_changed_callback(addr_str)
                            print(f"[写入回调] 已通知GUI刷新地址: {addr_str}")
                        except Exception as e:
                            print(f"[写入回调] 通知GUI刷新失败: {e}")
                
                # 返回CPU运行状态
                try:
                    return snap7.server.S7CpuStatusRun
                except AttributeError:
                    # 如果S7CpuStatusRun不存在，返回数值
                    return 0x08  # S7CpuStatusRun的值
            else:
                # 其他区域也返回运行状态
                try:
                    return snap7.server.S7CpuStatusRun
                except AttributeError:
                    return 0x08
        except Exception as e:
            print(f"[写入回调] 错误: {e}")
            import traceback
            traceback.print_exc()
            # 返回CPU停止状态
            try:
                return snap7.server.S7CpuStatusStop
            except AttributeError:
                return 0x00  # S7CpuStatusStop的值
    
    def _event_callback(self, *args, **kwargs):
        """事件回调函数"""
        # snap7的events回调参数可能因版本而异，使用*args和**kwargs兼容
        pass
    
    def _register_db_area_ctypes(self, block_num: int):
        """
        使用ctypes注册DB数据区域
        
        注意：根据测试，register_area在某些版本可能不可用
        如果注册失败，将完全依赖回调函数处理数据
        """
        try:
            if not self.server:
                return False
            
            # 获取数据块大小（至少256字节）
            max_addr = max(self.data_blocks[block_num].keys()) if self.data_blocks[block_num] else 0
            block_size = max(256, max_addr + 1)
            
            # 创建ctypes数组
            c_array = (ctypes.c_uint8 * block_size)()
            
            # 填充已有数据
            for addr, value in self.data_blocks[block_num].items():
                if 0 <= addr < block_size:
                    c_array[addr] = value
            
            # 尝试多种方式注册
            # 方法1：直接传递数组
            try:
                self.server.register_area(0x84, block_num, c_array)
                print(f"成功注册DB{block_num}（方法1，大小={block_size}字节）")
                # 保存数组引用，防止被垃圾回收
                if not hasattr(self, '_registered_arrays'):
                    self._registered_arrays = {}
                self._registered_arrays[block_num] = c_array
                return True
            except Exception as e1:
                print(f"方法1失败: {e1}")
            
            # 方法2：使用ctypes.byref传递指针
            try:
                self.server.register_area(0x84, block_num, ctypes.byref(c_array))
                print(f"成功注册DB{block_num}（方法2，大小={block_size}字节）")
                if not hasattr(self, '_registered_arrays'):
                    self._registered_arrays = {}
                self._registered_arrays[block_num] = c_array
                return True
            except Exception as e2:
                print(f"方法2失败: {e2}")
            
            # 方法3：使用bytearray（某些版本可能支持）
            try:
                ba = bytearray(block_size)
                for addr, value in self.data_blocks[block_num].items():
                    if 0 <= addr < block_size:
                        ba[addr] = value
                self.server.register_area(0x84, block_num, ba)
                print(f"成功注册DB{block_num}（方法3，大小={block_size}字节）")
                if not hasattr(self, '_registered_arrays'):
                    self._registered_arrays = {}
                self._registered_arrays[block_num] = ba
                return True
            except Exception as e3:
                print(f"方法3失败: {e3}")
            
            # 所有方法都失败，将依赖回调函数
            print(f"警告：DB{block_num}注册失败，将完全依赖回调函数处理数据")
            return False
            
        except Exception as e:
            print(f"注册DB{block_num}区域时发生异常: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _read_events_callback(self, event):
        """
        读取事件回调函数
        
        当使用register_area注册数据块后，snap7会直接从注册的数组中读取数据
        但如果需要特殊处理（如地址转换、数据验证等），可以在这里实现
        
        注意：使用register_area时，数据应该已经存储在注册的数组中
        这个回调主要用于日志记录和调试
        """
        try:
            # 从事件中提取信息
            # 根据snap7文档，事件对象可能有不同的属性名
            area_code = None
            db_number = None
            start = None
            size = None
            
            # 尝试多种方式获取事件参数
            if hasattr(event, 'EvtParam1'):
                area_code = event.EvtParam1
                db_number = event.EvtParam2
                start = event.EvtParam3
                size = event.EvtParam4
            elif hasattr(event, 'param1'):
                area_code = event.param1
                db_number = event.param2
                start = event.param3
                size = event.param4
            else:
                # 尝试从字符串表示中解析
                event_str = str(event)
                print(f"[读取事件] 事件对象: {event_str}")
                # 从日志中可以看到格式，尝试解析
                import re
                match = re.search(r'param1:\s*(\d+).*param2:\s*(\d+).*param3:\s*(\d+).*param4:\s*(\d+)', event_str)
                if match:
                    area_code = int(match.group(1))
                    db_number = int(match.group(2))
                    start = int(match.group(3))
                    size = int(match.group(4))
            
            print('_read_events_callback', area_code, db_number, start, size)
            if area_code is not None and db_number is not None and start is not None and size is not None:
                print(f"[读取事件] DB{db_number} 区域{area_code} 地址{start} 大小{size}字节")
                
                # 检查是否有注册的数组
                if hasattr(self, '_registered_arrays') and db_number in self._registered_arrays:
                    c_array = self._registered_arrays[db_number]
                    if isinstance(c_array, tuple):
                        c_array = c_array[0]
                    
                    # 读取数据用于验证（直接使用地址，不转换）
                    if 0 <= start < len(c_array) and start + size <= len(c_array):
                        data_bytes = bytes(c_array[start:start + size])
                        print(f"[读取事件] 从注册数组读取: 字节地址{start} 大小{size} 数据={data_bytes.hex()}")
                        
                        # 检查是否匹配配置的地址（直接比较地址，不转换）
                        for addr_str, addr_config in self.address_configs.items():
                            parsed = AddressParser.parse(addr_str)
                            if parsed:
                                block, addr_start, dtype, length = parsed
                                # 直接使用地址，不进行转换
                                # 检查地址范围是否匹配
                                if block == db_number:
                                    addr_end = addr_start + length - 1
                                    read_end = start + size - 1
                                    # 检查地址范围是否重叠
                                    if not (addr_end < start or addr_start > read_end):
                                        # 地址范围有重叠
                                        if dtype == 'S':  # 字符串类型
                                            # 尝试解析字符串
                                            try:
                                                # 如果读取的地址从配置地址开始，直接解析
                                                if start == addr_start:
                                                    # 读取完整字符串数据
                                                    str_bytes = bytes(c_array[start:start + length])
                                                    # 找到第一个0的位置
                                                    end_pos = length
                                                    for i in range(min(length, len(str_bytes))):
                                                        if str_bytes[i] == 0:
                                                            end_pos = i
                                                            break
                                                    str_content = str_bytes[:end_pos].decode('utf-8', errors='replace')
                                                    print(f"[读取事件] ✓ 字符串匹配: {addr_str} 读取地址={start} 配置地址={addr_start} 长度={length} 内容='{str_content}' 原始数据={str_bytes.hex()}")
                                                elif start == addr_start + 2:
                                                    # 主站从地址+2开始读取（跳过了2字节头部）
                                                    print(f"[读取事件] ⚠ 字符串读取偏移: {addr_str} 主站从地址{start}读取（配置地址{addr_start}+2），可能期望有2字节头部")
                                                    # 读取字符串内容（从地址+2开始）
                                                    content_length = length - 2
                                                    if start + content_length <= len(c_array):
                                                        str_bytes = bytes(c_array[start:start + content_length])
                                                        end_pos = content_length
                                                        for i in range(min(content_length, len(str_bytes))):
                                                            if str_bytes[i] == 0:
                                                                end_pos = i
                                                                break
                                                        str_content = str_bytes[:end_pos].decode('utf-8', errors='replace')
                                                        print(f"[读取事件] 从偏移地址读取的字符串内容: '{str_content}'")
                                            except Exception as e:
                                                print(f"[读取事件] 解析字符串错误: {e}")
                                        elif size == 2 and dtype == 'W':  # 字类型
                                            import struct
                                            value = struct.unpack('>H', data_bytes)[0]
                                            if addr_start == start:
                                                print(f"[读取事件] ✓ 字匹配: {addr_str} 当前值={value}")
                                            else:
                                                print(f"[读取事件] 检查: {addr_str} 配置地址={addr_start} 请求地址={start}")
                    else:
                        print(f"[读取事件] 警告: 地址超出范围 (start={start}, size={size}, array_size={len(c_array)})")
                else:
                    print(f"[读取事件] 警告: DB{db_number}未找到注册的数组")
            else:
                print(f"[读取事件] 无法解析事件参数: {event}")
        except Exception as e:
            print(f"[读取事件] 错误: {e}")
            import traceback
            traceback.print_exc()
    
    def _register_db_area_simple(self, block_num: int):
        """
        注册DB区域 - 使用ctypes数组（snap7需要C类型）
        
        关键：snap7的register_area需要ctypes数组，而不是bytearray
        """
        try:
            if not self.server:
                return False
            
            # 获取数据块大小（至少256字节）
            max_addr = max(self.data_blocks[block_num].keys()) if self.data_blocks[block_num] else 0
            block_size = max(256, max_addr + 1)
            
            # 创建ctypes数组（这是关键！snap7需要C类型）
            c_array = (ctypes.c_uint8 * block_size)()
            
            # 填充数据（确保所有数据都已写入）
            print(f"[注册] DB{block_num} 数据块内容: {dict(list(self.data_blocks[block_num].items())[:10])}...")  # 打印前10个
            for addr, value in self.data_blocks[block_num].items():
                if 0 <= addr < block_size:
                    c_array[addr] = value
                    if addr >= 6550 and addr <= 6555:  # 打印DBW3276附近的数据
                        print(f"[注册] DB{block_num} 地址{addr} = {value} (字节)")
            
            # 尝试多种方式注册
            # 方法1：使用snap7.SrvArea.DB常量（这是正确的方式！）
            try:
                area_code = snap7.SrvArea.DB
                self.server.register_area(area_code, block_num, c_array)
                print(f"✓ 成功注册DB{block_num}（方法1: ctypes数组 + snap7.SrvArea.DB，大小={block_size}字节）")
                if not hasattr(self, '_registered_arrays'):
                    self._registered_arrays = {}
                self._registered_arrays[block_num] = c_array
                return True
            except Exception as e1:
                print(f"方法1失败: {e1}")
            
            # 方法2：使用ctypes数组 + 132（十进制）
            try:
                self.server.register_area(132, block_num, c_array)
                print(f"✓ 成功注册DB{block_num}（方法2: ctypes数组 + 132，大小={block_size}字节）")
                if not hasattr(self, '_registered_arrays'):
                    self._registered_arrays = {}
                self._registered_arrays[block_num] = c_array
                return True
            except Exception as e2:
                print(f"方法2失败: {e2}")
            
            # 方法3：使用ctypes数组 + 0x84
            try:
                self.server.register_area(0x84, block_num, c_array)
                print(f"✓ 成功注册DB{block_num}（方法3: ctypes数组 + 0x84，大小={block_size}字节）")
                if not hasattr(self, '_registered_arrays'):
                    self._registered_arrays = {}
                self._registered_arrays[block_num] = c_array
                return True
            except Exception as e3:
                print(f"方法3失败: {e3}")
            
            # 方法3：使用ctypes.c_char数组
            try:
                c_char_array = (ctypes.c_char * block_size)()
                for addr, value in self.data_blocks[block_num].items():
                    if 0 <= addr < block_size:
                        c_char_array[addr] = value
                self.server.register_area(132, block_num, c_char_array)
                print(f"✓ 成功注册DB{block_num}（方法3: c_char数组 + 132，大小={block_size}字节）")
                if not hasattr(self, '_registered_arrays'):
                    self._registered_arrays = {}
                self._registered_arrays[block_num] = c_char_array
                return True
            except Exception as e3:
                print(f"方法3失败: {e3}")
            
            # 方法4：使用ctypes指针
            try:
                ptr = ctypes.cast(c_array, ctypes.POINTER(ctypes.c_uint8))
                self.server.register_area(132, block_num, ptr)
                print(f"✓ 成功注册DB{block_num}（方法4: ctypes指针 + 132，大小={block_size}字节）")
                if not hasattr(self, '_registered_arrays'):
                    self._registered_arrays = {}
                self._registered_arrays[block_num] = (c_array, ptr)  # 保存两者防止GC
                return True
            except Exception as e4:
                print(f"方法4失败: {e4}")
            
            print(f"✗ 所有注册方法都失败，DB{block_num}将无法通过register_area访问")
            print(f"  注意：snap7可能需要特定版本或配置")
            return False
        except Exception as e:
            print(f"注册DB{block_num}时发生异常: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _sync_data_to_registered_array(self, block_num: int):
        """同步数据块数据到已注册的数组"""
        try:
            if hasattr(self, '_registered_arrays') and block_num in self._registered_arrays:
                c_array = self._registered_arrays[block_num]
                if isinstance(c_array, tuple):
                    c_array = c_array[0]
                
                # 同步所有数据
                for addr, value in self.data_blocks[block_num].items():
                    if 0 <= addr < len(c_array):
                        c_array[addr] = value
                print(f"[同步数据] DB{block_num} 所有数据已同步到注册的数组")
        except Exception as e:
            print(f"[同步数据] 同步失败: {e}")
    
    def _update_server_data(self, block_num: int, byte_addr: int = None, bytes_data: bytes = None):
        """
        更新snap7服务器数据块
        
        关键：如果数据块已通过register_area注册，需要同步更新已注册的ctypes数组
        因为主站直接读取的是注册的数组，而不是self.data_blocks
        """
        try:
            # 如果数据块已注册，需要更新已注册的数组
            if hasattr(self, '_registered_arrays') and block_num in self._registered_arrays:
                c_array = self._registered_arrays[block_num]
                
                # 如果传入的是元组（包含数组和指针），取数组
                if isinstance(c_array, tuple):
                    c_array = c_array[0]
                
                # 更新数组中的数据
                if byte_addr is not None and bytes_data is not None:
                    # 直接更新指定位置的数据
                    for i, byte_val in enumerate(bytes_data):
                        if 0 <= byte_addr + i < len(c_array):
                            c_array[byte_addr + i] = byte_val
                else:
                    # 同步整个数据块
                    for addr, value in self.data_blocks[block_num].items():
                        if 0 <= addr < len(c_array):
                            c_array[addr] = value
                
                print(f"[更新数据] DB{block_num} 地址{byte_addr} 已同步到注册的数组")
        except Exception as e:
            print(f"[更新数据] 同步失败: {e}")
            import traceback
            traceback.print_exc()
    
    def get_all_addresses(self) -> list:
        """获取所有已配置的地址"""
        return list(self.address_configs.keys())
    
    def remove_address(self, address: str) -> bool:
        """删除地址"""
        if address in self.address_configs:
            del self.address_configs[address]
            return True
        return False

