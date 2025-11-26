"""
PLC仿真从站主程序
GUI界面和主逻辑
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
import time
from typing import Any
from address_parser import AddressParser
from plc_server import PLCServer
from config_manager import ConfigManager
from i18n import t, set_language, get_language, LANGUAGES


def _normalize_display_type(display_type: str) -> str:
    """
    规范化display_type，兼容中英文
    将中文或英文的display_type转换为当前语言的display_type
    """
    # 定义所有可能的display_type值
    type_map = {
        # 中文
        '整数': 'data_type_integer',
        '浮点': 'data_type_float',
        '字符串': 'data_type_string',
        '布尔': 'data_type_boolean',
        # 英文
        'Integer': 'data_type_integer',
        'Float': 'data_type_float',
        'String': 'data_type_string',
        'Boolean': 'data_type_boolean',
    }
    
    # 如果是键名，直接返回翻译后的值
    if display_type in ('data_type_integer', 'data_type_float', 'data_type_string', 'data_type_boolean'):
        return t(display_type)
    
    # 如果是中文或英文值，转换为键名再翻译
    if display_type in type_map:
        return t(type_map[display_type])
    
    # 如果已经是当前语言的翻译值，直接返回
    current_lang = get_language()
    for lang_code, translations in LANGUAGES.items():
        if display_type in translations.values():
            # 找到对应的键
            for key, value in translations.items():
                if value == display_type and key.startswith('data_type_'):
                    return t(key)
    
    # 默认返回整数
    return t('data_type_integer')


class PLCSimulatorGUI:
    """PLC仿真器GUI"""
    
    def __init__(self, root):
        self.root = root
        self.root.geometry("900x600")
        
        # 配置管理器
        self.config_manager = ConfigManager()
        self.config = self.config_manager.load_config()
        
        # 设置语言（从配置中读取，默认中文）
        language = self.config.get('language', 'zh_CN')
        set_language(language)
        self.root.title(t('window_title'))
        
        # PLC服务器
        self.plc_server = None
        self.server_running = False
        
        # 创建界面
        self.create_widgets()
        
        # 加载配置
        self.load_config()
        
        # 启动值更新线程
        self.value_update_thread = None
        self.value_update_running = False
        self.refresh_paused = False  # 刷新暂停标志
        self.start_value_update()
    
    def create_widgets(self):
        """创建界面组件"""
        # 顶部控制面板
        control_frame = ttk.Frame(self.root, padding="10")
        control_frame.pack(fill=tk.X)
        
        # 服务器控制
        self.server_port_label = ttk.Label(control_frame, text=t('server_port'))
        self.server_port_label.grid(row=0, column=0, padx=5)
        self.port_var = tk.StringVar(value=str(self.config.get('server_port', 102)))
        port_entry = ttk.Entry(control_frame, textvariable=self.port_var, width=10)
        port_entry.grid(row=0, column=1, padx=5)
        
        self.rack_label = ttk.Label(control_frame, text=t('rack'))
        self.rack_label.grid(row=0, column=2, padx=5)
        self.rack_var = tk.StringVar(value=str(self.config.get('rack', 0)))
        rack_entry = ttk.Entry(control_frame, textvariable=self.rack_var, width=5)
        rack_entry.grid(row=0, column=3, padx=5)
        
        self.slot_label = ttk.Label(control_frame, text=t('slot'))
        self.slot_label.grid(row=0, column=4, padx=5)
        self.slot_var = tk.StringVar(value=str(self.config.get('slot', 1)))
        slot_entry = ttk.Entry(control_frame, textvariable=self.slot_var, width=5)
        slot_entry.grid(row=0, column=5, padx=5)
        
        self.start_btn = ttk.Button(control_frame, text=t('start_server'), command=self.start_server)
        self.start_btn.grid(row=0, column=6, padx=10)
        
        self.stop_btn = ttk.Button(control_frame, text=t('stop_server'), command=self.stop_server, state=tk.DISABLED)
        self.stop_btn.grid(row=0, column=7, padx=5)
        
        self.status_label = ttk.Label(control_frame, text=f"{t('status')} {t('status_not_started')}", foreground="red")
        self.status_label.grid(row=0, column=8, padx=10)
        
        # 语言切换按钮
        lang_btn = ttk.Button(control_frame, text=t('language'), command=self.switch_language)
        lang_btn.grid(row=0, column=9, padx=5)
        
        # 地址管理面板
        self.addr_frame = ttk.LabelFrame(self.root, text=t('address_management'), padding="10")
        self.addr_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 按钮栏
        btn_frame = ttk.Frame(self.addr_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.add_btn = ttk.Button(btn_frame, text=t('add_address'), command=self.add_address)
        self.add_btn.pack(side=tk.LEFT, padx=5)
        self.edit_btn = ttk.Button(btn_frame, text=t('edit_address'), command=self.edit_address)
        self.edit_btn.pack(side=tk.LEFT, padx=5)
        self.delete_btn = ttk.Button(btn_frame, text=t('delete_address'), command=self.delete_address)
        self.delete_btn.pack(side=tk.LEFT, padx=5)
        self.write_btn = ttk.Button(btn_frame, text=t('manual_write'), command=self.manual_write)
        self.write_btn.pack(side=tk.LEFT, padx=5)
        self.refresh_btn = ttk.Button(btn_frame, text=t('refresh_list'), command=self.refresh_address_list)
        self.refresh_btn.pack(side=tk.LEFT, padx=5)
        self.save_btn = ttk.Button(btn_frame, text=t('save_config'), command=self.save_config)
        self.save_btn.pack(side=tk.LEFT, padx=5)
        
        # 地址列表
        # 使用固定的英文列标识符（用于内部引用）
        self.column_ids = ('address', 'current_value', 'auto_write', 
                          'write_value', 'write_interval', 'auto_clear', 'clear_interval')
        self.tree = ttk.Treeview(self.addr_frame, columns=self.column_ids, show="headings", height=15)
        
        # 设置列标题（使用翻译后的文本）
        column_labels = (t('column_address'), t('column_current_value'), t('column_auto_write'), 
                        t('column_write_value'), t('column_write_interval'), t('column_auto_clear'), t('column_clear_interval'))
        for col_id, col_label in zip(self.column_ids, column_labels):
            self.tree.heading(col_id, text=col_label)
        
        # 设置列宽
        widths = [120, 100, 80, 100, 100, 80, 100]
        for i, col_id in enumerate(self.column_ids):
            self.tree.column(col_id, width=widths[i])
        
        # 滚动条
        self.scrollbar = ttk.Scrollbar(self.addr_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 状态信息栏（底部）
        self.status_frame = ttk.Frame(self.root, relief=tk.SUNKEN, borderwidth=1)
        self.status_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=0, pady=0)
        
        self.status_bar_label = ttk.Label(self.status_frame, text=t('status_bar_text'), anchor=tk.W, padding="5")
        self.status_bar_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
    
    def switch_language(self):
        """切换语言"""
        current_lang = get_language()
        new_lang = 'en_US' if current_lang == 'zh_CN' else 'zh_CN'
        set_language(new_lang)
        
        # 保存语言设置到配置
        self.config['language'] = new_lang
        self.config_manager.save_config(self.config)
        
        # 更新界面文本
        self.update_ui_text()
    
    def update_ui_text(self):
        """更新界面文本"""
        # 更新窗口标题
        self.root.title(t('window_title'))
        
        # 更新标签文本
        self.server_port_label.config(text=t('server_port'))
        self.rack_label.config(text=t('rack'))
        self.slot_label.config(text=t('slot'))
        
        # 更新按钮文本
        self.start_btn.config(text=t('start_server'))
        self.stop_btn.config(text=t('stop_server'))
        self.add_btn.config(text=t('add_address'))
        self.edit_btn.config(text=t('edit_address'))
        self.delete_btn.config(text=t('delete_address'))
        self.write_btn.config(text=t('manual_write'))
        self.refresh_btn.config(text=t('refresh_list'))
        self.save_btn.config(text=t('save_config'))
        
        # 更新状态标签
        if self.server_running:
            port = int(self.port_var.get())
            self.status_label.config(text=f"{t('status')} {t('status_running_port', port=port)}", foreground="green")
        else:
            self.status_label.config(text=f"{t('status')} {t('status_not_started')}", foreground="red")
        
        # 更新地址管理面板标题
        self.addr_frame.config(text=t('address_management'))
        
        # 更新表格列标题（使用固定的列标识符，只更新显示文本）
        column_labels = (t('column_address'), t('column_current_value'), t('column_auto_write'), 
                        t('column_write_value'), t('column_write_interval'), t('column_auto_clear'), t('column_clear_interval'))
        for col_id, col_label in zip(self.column_ids, column_labels):
            self.tree.heading(col_id, text=col_label)
        
        # 更新状态栏
        self.status_bar_label.config(text=t('status_bar_text'))
        
        # 刷新地址列表（更新列标题）
        self.refresh_address_list()
    
    def start_server(self):
        """启动服务器"""
        try:
            port = int(self.port_var.get())
            rack = int(self.rack_var.get())
            slot = int(self.slot_var.get())
        except ValueError:
            messagebox.showerror(t('error'), t('error_invalid_port'))
            return
        
        if self.plc_server:
            self.plc_server.stop()
        
        self.plc_server = PLCServer(port=port, rack=rack, slot=slot)
        
        # 注册值改变回调，用于刷新地址列表
        self.plc_server.on_value_changed_callback = self._on_address_value_changed
        
        # 重新加载所有地址到服务器
        for addr_config in self.config.get('addresses', []):
            address = addr_config['address']
            # 从配置中读取初始值，兼容旧配置（default_value）
            initial_value = addr_config.get('initial_value', addr_config.get('default_value', 0))
            self.plc_server.add_address(address, initial_value, addr_config)
        
        if self.plc_server.start():
            self.server_running = True
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            self.status_label.config(text=f"{t('status')} {t('status_running_port', port=port)}", foreground="green")
        else:
            messagebox.showerror(t('error'), t('error_server_start_failed'))
    
    def stop_server(self):
        """停止服务器"""
        if self.plc_server:
            self.plc_server.stop()
            self.plc_server = None
        
        self.server_running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_label.config(text=f"{t('status')} {t('status_stopped')}", foreground="red")
    
    def add_address(self):
        """添加地址对话框"""
        # 暂停自动刷新
        self.refresh_paused = True
        dialog = AddressDialog(self.root, t('dialog_add_address'))
        # 恢复自动刷新
        self.refresh_paused = False
        if dialog.result:
            address, initial_value, config = dialog.result
            
            # 验证地址格式
            if not AddressParser.validate(address):
                messagebox.showerror(t('error'), f"{t('error_invalid_address')}: {address}")
                return
            
            # 添加到配置（保存初始值和显示类型）
            addr_config = self.config_manager.add_address(
                address, initial_value,
                config.get('auto_write', False),
                config.get('write_interval', 0),
                config.get('write_value'),
                config.get('auto_clear', False),
                config.get('clear_interval', 0)
            )
            # 保存显示类型
            if 'display_type' in config:
                addr_config['display_type'] = config['display_type']
            
            if 'addresses' not in self.config:
                self.config['addresses'] = []
            
            self.config['addresses'].append(addr_config)
            
            # 如果服务器运行中，添加到服务器（初始值设为0或用户输入的值）
            if self.plc_server and self.server_running:
                self.plc_server.add_address(address, initial_value, addr_config)
            
            # 更新列表
            self.refresh_address_list()
    
    def edit_address(self):
        """编辑地址"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning(t('error'), t('error_no_address_selected'))
            return
        
        item = self.tree.item(selection[0])
        address = item['values'][0]
        
        # 查找配置
        addr_config = None
        for cfg in self.config.get('addresses', []):
            if cfg['address'] == address:
                addr_config = cfg
                break
        
        if not addr_config:
            return
        
        # 暂停自动刷新
        self.refresh_paused = True
        # 打开编辑对话框
        dialog = AddressDialog(self.root, t('dialog_edit_address'), address, addr_config)
        # 恢复自动刷新
        self.refresh_paused = False
        if dialog.result:
            new_address, initial_value, new_config = dialog.result
            
            # 更新配置（保存初始值和显示类型）
            addr_config.update(new_config)
            addr_config['initial_value'] = initial_value  # 保存初始值
            
            # 如果地址改变了，需要更新
            if new_address != address:
                addr_config['address'] = new_address
                # 从服务器删除旧地址
                if self.plc_server:
                    self.plc_server.remove_address(address)
                # 添加新地址（使用用户输入的初始值）
                if self.plc_server and self.server_running:
                    self.plc_server.add_address(new_address, initial_value, addr_config)
            else:
                # 更新服务器中的值（使用用户输入的初始值）
                if self.plc_server and self.server_running:
                    self.plc_server.write_address(address, initial_value)
                    self.plc_server.address_configs[address] = addr_config
            
            self.refresh_address_list()
    
    def delete_address(self):
        """删除地址"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning(t('error'), t('error_no_address_selected'))
            return
        
        if not messagebox.askyesno(t('confirm'), t('confirm_delete')):
            return
        
        item = self.tree.item(selection[0])
        address = item['values'][0]
        
        # 从配置中删除
        self.config['addresses'] = [
            cfg for cfg in self.config.get('addresses', [])
            if cfg['address'] != address
        ]
        
        # 从服务器删除
        if self.plc_server:
            self.plc_server.remove_address(address)
        
        self.refresh_address_list()
    
    def manual_write(self):
        """手动写入值"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning(t('error'), t('error_no_address_selected'))
            return
        
        if not self.server_running:
            messagebox.showwarning(t('error'), t('error_server_start_failed'))
            return
        
        item = self.tree.item(selection[0])
        address = item['values'][0]
        
        # 查找配置以确定显示类型
        addr_config = None
        for cfg in self.config.get('addresses', []):
            if cfg['address'] == address:
                addr_config = cfg
                break
        
        if not addr_config:
            return
        
        # 获取显示类型（优先使用配置中的，否则根据地址解析）
        display_type = _normalize_display_type(addr_config.get('display_type', t('data_type_integer')))
        parsed = AddressParser.parse(address)
        if not parsed:
            return
        
        _, _, data_type, _ = parsed
        
        # 暂停自动刷新
        self.refresh_paused = True
        # 根据显示类型提示用户
        if display_type == t('data_type_string'):
            prompt = t('prompt_write_string', address=address)
        elif display_type == t('data_type_float'):
            prompt = t('prompt_write_float', address=address)
        elif display_type == t('data_type_boolean'):
            prompt = t('prompt_write_boolean', address=address)
        else:  # 整数
            prompt = t('prompt_write_integer', address=address)
        
        # 获取输入值
        value_str = simpledialog.askstring(t('manual_write'), prompt)
        # 恢复自动刷新
        self.refresh_paused = False
        if value_str is None:
            return
        
        # 根据显示类型解析输入值
        try:
            if display_type == t('data_type_string'):  # 字符串
                value = value_str
            elif display_type == t('data_type_float'):  # 浮点数
                value = float(value_str)
            elif display_type == t('data_type_boolean'):  # 布尔值
                lower_str = value_str.lower()
                if lower_str in ('0', 'false', t('no').lower(), 'n', 'no'):
                    value = False
                elif lower_str in ('1', 'true', t('yes').lower(), 'y', 'yes'):
                    value = True
                else:
                    raise ValueError(t('error_must_be_boolean'))
            else:  # 整数
                # 根据地址类型验证范围
                if data_type == 'B':  # 字节
                    val = int(value_str)
                    if val < 0 or val > 255:
                        raise ValueError(t('error_byte_range'))
                    value = val
                elif data_type == 'W':  # 字
                    val = int(value_str)
                    if val < 0 or val > 65535:
                        raise ValueError(t('error_word_range'))
                    value = val
                else:  # 其他整数类型
                    value = int(value_str)
        except ValueError as e:
            error_msg = str(e)
            if error_msg in (t('error_must_be_boolean'), t('error_byte_range'), t('error_word_range')):
                pass  # 使用翻译后的错误消息
            else:
                error_msg = t('error_enter_valid_type', display_type=display_type)
            messagebox.showerror(t('error'), error_msg)
            return
        
        # 写入值
        if self.plc_server:
            if self.plc_server.write_address(address, value):
                messagebox.showinfo(t('success'), f"{t('info_write_success')}: {address} = {value}")
                self.refresh_address_list()
            else:
                messagebox.showerror(t('error'), t('error_write_failed'))
    
    def save_config(self):
        """保存配置"""
        # 保存服务器配置
        try:
            self.config['server_port'] = int(self.port_var.get())
            self.config['rack'] = int(self.rack_var.get())
            self.config['slot'] = int(self.slot_var.get())
        except ValueError:
            messagebox.showerror(t('error'), t('error_invalid_port'))
            return
        
        if self.config_manager.save_config(self.config):
            messagebox.showinfo(t('success'), t('info_config_saved'))
        else:
            messagebox.showerror(t('error'), t('error_save_config_failed'))
    
    def load_config(self):
        """加载配置"""
        self.config = self.config_manager.load_config()
        self.refresh_address_list()
    
    def refresh_address_list(self, update_values_only=False):
        """
        刷新地址列表
        
        Args:
            update_values_only: 如果为True，只更新当前值列，不重建整个列表
        """
        # 如果只是更新值，且列表已存在，只更新当前值列
        if update_values_only:
            for item in self.tree.get_children():
                values = list(self.tree.item(item, 'values'))
                if len(values) > 0:
                    address = values[0]
                    # 查找配置以获取显示类型
                    addr_config = None
                    for cfg in self.config.get('addresses', []):
                        if cfg['address'] == address:
                            addr_config = cfg
                            break
                    display_type = _normalize_display_type(addr_config.get('display_type', t('data_type_integer')) if addr_config else t('data_type_integer'))
                    
                    # 读取当前值
                    current_value = 0
                    if self.plc_server and self.server_running:
                        read_value = self.plc_server.read_address(address)
                        if read_value is not None:
                            # 根据显示类型格式化显示值
                            current_value = self._format_value_for_display(read_value, display_type)
                    else:
                        # 如果服务器未运行，显示配置中的初始值
                        if addr_config:
                            initial_val = addr_config.get('initial_value', addr_config.get('default_value', 0))
                            current_value = self._format_value_for_display(initial_val, display_type)
                    # 只更新当前值列（第2列，索引为1）
                    values[1] = current_value
                    self.tree.item(item, values=values)
            return
        
        # 完全刷新：清空列表
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 添加地址
        for addr_config in self.config.get('addresses', []):
            address = addr_config['address']
            display_type = _normalize_display_type(addr_config.get('display_type', t('data_type_integer')))
            
            # 读取当前值
            current_value = 0
            if self.plc_server and self.server_running:
                read_value = self.plc_server.read_address(address)
                if read_value is not None:
                    # 根据显示类型格式化显示值
                    current_value = self._format_value_for_display(read_value, display_type)
                else:
                    # 如果读取失败，使用配置中的初始值
                    initial_val = addr_config.get('initial_value', addr_config.get('default_value', 0))
                    current_value = self._format_value_for_display(initial_val, display_type)
            else:
                # 如果服务器未运行，显示配置中的初始值
                initial_val = addr_config.get('initial_value', addr_config.get('default_value', 0))
                current_value = self._format_value_for_display(initial_val, display_type)
            
            # 格式化显示
            auto_write = t('yes') if addr_config.get('auto_write', False) else t('no')
            write_value = addr_config.get('write_value', '')
            # 格式化写入值显示（根据显示类型）
            if write_value != '' and write_value is not None:
                write_value = self._format_value_for_display(write_value, display_type)
            write_interval = addr_config.get('write_interval', 0)
            auto_clear = t('yes') if addr_config.get('auto_clear', False) else t('no')
            clear_interval = addr_config.get('clear_interval', 0)
            
            self.tree.insert("", tk.END, values=(
                address,
                current_value,
                auto_write,
                write_value,
                write_interval,
                auto_clear,
                clear_interval
            ))
    
    def start_value_update(self):
        """启动值更新线程"""
        self.value_update_running = True
        self.value_update_thread = threading.Thread(target=self._update_values_loop, daemon=True)
        self.value_update_thread.start()
    
    def _update_values_loop(self):
        """值更新循环 - 只更新当前值，不重建列表"""
        # 保存上次的值，用于检测变化
        last_values = {}
        
        while self.value_update_running:
            try:
                if self.server_running and not self.refresh_paused:
                    # 检查值是否有变化
                    values_changed = False
                    current_values = {}
                    
                    for addr_config in self.config.get('addresses', []):
                        address = addr_config['address']
                        if self.plc_server:
                            read_value = self.plc_server.read_address(address)
                            if read_value is not None:
                                current_values[address] = read_value
                                # 检查值是否变化
                                if address not in last_values or last_values[address] != read_value:
                                    values_changed = True
                    
                    # 如果有值变化，立即刷新
                    if values_changed:
                        self.root.after(0, lambda: self.refresh_address_list(update_values_only=True))
                    
                    # 更新上次的值
                    last_values = current_values
                    
                    # 即使没有变化，也定期刷新（每5秒）
                    # 但只在有变化时立即刷新
                time.sleep(0.5)  # 每0.5秒检查一次（提高响应速度）
            except:
                break
    
    def _format_value_for_display(self, value: Any, display_type: str) -> str:
        """
        根据显示类型格式化值用于显示
        
        Args:
            value: 要格式化的值
            display_type: 显示类型（整数、浮点、字符串、布尔）
            
        Returns:
            格式化后的字符串
        """
        if display_type == t('data_type_string'):
            return str(value) if value is not None else ""
        elif display_type == t('data_type_float'):
            if isinstance(value, float):
                return f"{value:.6f}".rstrip('0').rstrip('.')
            elif isinstance(value, int):
                return str(value)
            else:
                try:
                    return f"{float(value):.6f}".rstrip('0').rstrip('.')
                except:
                    return str(value)
        elif display_type == t('data_type_boolean'):
            if isinstance(value, bool):
                return "1" if value else "0"
            elif isinstance(value, (int, float)):
                return "1" if value else "0"
            else:
                return str(value)
        else:  # 整数
            if isinstance(value, float):
                # 如果是浮点数但显示类型是整数，转换为整数
                return str(int(value))
            else:
                return str(value)
    
    def _on_address_value_changed(self, address: str):
        """地址值改变回调 - 立即刷新该地址的显示"""
        try:
            if not self.refresh_paused:
                # 立即刷新地址列表（只更新值）
                self.root.after(0, lambda: self.refresh_address_list(update_values_only=True))
        except Exception as e:
            print(f"{t('refresh_address_list_error')}: {e}")
    
    def on_closing(self):
        """窗口关闭事件"""
        self.value_update_running = False
        if self.plc_server:
            self.plc_server.stop()
        self.save_config()
        self.root.destroy()


class AddressDialog:
    """地址配置对话框"""
    
    def __init__(self, parent, title, address="", config=None):
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("500x400")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 地址输入
        ttk.Label(self.dialog, text=t('label_address')).grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        self.address_var = tk.StringVar(value=address)
        ttk.Entry(self.dialog, textvariable=self.address_var, width=30).grid(row=0, column=1, padx=10, pady=10)
        
        # 数据类型选择
        ttk.Label(self.dialog, text=t('label_data_type')).grid(row=1, column=0, padx=10, pady=10, sticky=tk.W)
        # 根据地址解析或配置确定默认数据类型
        default_display_type = t('data_type_integer')  # 默认值
        if config and 'display_type' in config:
            default_display_type = _normalize_display_type(config['display_type'])
        else:
            # 根据地址解析自动判断
            parsed = AddressParser.parse(address)
            if parsed:
                _, _, data_type, _ = parsed
                if data_type == 'S':
                    default_display_type = t('data_type_string')
                elif data_type == 'D':
                    # 检查初始值或写入值是否为浮点数
                    initial_val = config.get('initial_value', config.get('default_value', 0)) if config else 0
                    write_val = config.get('write_value', None) if config else None
                    if isinstance(initial_val, float) or isinstance(write_val, float):
                        default_display_type = t('data_type_float')
                    else:
                        default_display_type = t('data_type_integer')
                elif data_type == 'X':
                    default_display_type = t('data_type_boolean')
                else:
                    default_display_type = t('data_type_integer')
        
        self.display_type_var = tk.StringVar(value=default_display_type)
        display_type_combo = ttk.Combobox(self.dialog, textvariable=self.display_type_var, 
                                         values=[t('data_type_integer'), t('data_type_float'), t('data_type_string'), t('data_type_boolean')], 
                                         state="readonly", width=27)
        display_type_combo.grid(row=1, column=1, padx=10, pady=10, sticky=tk.W)
        
        # 字符串长度（仅当数据类型为字符串时显示）
        self.string_length_label = ttk.Label(self.dialog, text=t('label_string_length'))
        self.string_length_var = tk.StringVar(value="20")  # 默认20字节
        # 从地址中提取长度，或从配置中读取
        if config and 'string_length' in config:
            self.string_length_var.set(str(config['string_length']))
        else:
            # 尝试从地址中提取长度
            parsed = AddressParser.parse(address)
            if parsed:
                _, _, data_type, data_length = parsed
                if data_type == 'S' or (_normalize_display_type(default_display_type) == t('data_type_string') and data_type == 'B'):
                    self.string_length_var.set(str(data_length))
        self.string_length_entry = ttk.Entry(self.dialog, textvariable=self.string_length_var, width=30)
        
        # 初始值（可选，用于添加地址时设置初始值）
        # 获取初始值，优先从配置中读取，兼容旧配置
        if config:
            initial_val = config.get('initial_value', config.get('default_value', 0))
        else:
            initial_val = 0
        # 格式化显示初始值
        if isinstance(initial_val, bool):
            initial_val_str = "1" if initial_val else "0"
        elif isinstance(initial_val, float):
            initial_val_str = f"{initial_val:.6f}".rstrip('0').rstrip('.')
        else:
            initial_val_str = str(initial_val)
        self.initial_value_var = tk.StringVar(value=initial_val_str)
        self.initial_value_entry = ttk.Entry(self.dialog, textvariable=self.initial_value_var, width=30)
        self.initial_value_entry.grid(row=2, column=1, padx=10, pady=10)
        # 保存初始值标签引用（在创建所有控件后创建，避免重复）
        self.initial_value_label = ttk.Label(self.dialog, text=t('label_initial_value'))
        self.initial_value_label.grid(row=2, column=0, padx=10, pady=10, sticky=tk.W)
        self.help_label = ttk.Label(self.dialog, text=t('help_general'), font=("", 8))
        self.help_label.grid(row=3, column=1, padx=10, pady=0, sticky=tk.W)
        
        # 自动写入
        self.auto_write_var = tk.BooleanVar(value=config.get('auto_write', False) if config else False)
        self.auto_write_check = ttk.Checkbutton(self.dialog, text=t('check_auto_write'), variable=self.auto_write_var)
        self.auto_write_check.grid(row=4, column=0, columnspan=2, padx=10, pady=5, sticky=tk.W)
        
        # 保存标签引用，避免重复创建
        self.write_value_label = ttk.Label(self.dialog, text=t('label_write_value'))
        self.write_value_label.grid(row=5, column=0, padx=10, pady=5, sticky=tk.W)
        write_val = config.get('write_value', '') if config else ''
        # 格式化显示写入值
        if write_val != '' and write_val is not None:
            if isinstance(write_val, bool):
                write_val_str = "1" if write_val else "0"
            elif isinstance(write_val, float):
                write_val_str = f"{write_val:.6f}".rstrip('0').rstrip('.')
            else:
                write_val_str = str(write_val)
        else:
            write_val_str = ''
        self.write_value_var = tk.StringVar(value=write_val_str)
        self.write_value_entry = ttk.Entry(self.dialog, textvariable=self.write_value_var, width=30)
        self.write_value_entry.grid(row=5, column=1, padx=10, pady=5)
        
        self.write_interval_label = ttk.Label(self.dialog, text=t('label_write_interval'))
        self.write_interval_label.grid(row=6, column=0, padx=10, pady=5, sticky=tk.W)
        write_int = config.get('write_interval', 0) if config else 0
        self.write_interval_var = tk.StringVar(value=str(write_int))
        self.write_interval_entry = ttk.Entry(self.dialog, textvariable=self.write_interval_var, width=30)
        self.write_interval_entry.grid(row=6, column=1, padx=10, pady=5)
        
        # 自动清零
        self.auto_clear_var = tk.BooleanVar(value=config.get('auto_clear', False) if config else False)
        self.auto_clear_check = ttk.Checkbutton(self.dialog, text=t('check_auto_clear'), variable=self.auto_clear_var)
        self.auto_clear_check.grid(row=7, column=0, columnspan=2, padx=10, pady=5, sticky=tk.W)
        
        self.clear_interval_label = ttk.Label(self.dialog, text=t('label_clear_interval'))
        self.clear_interval_label.grid(row=8, column=0, padx=10, pady=5, sticky=tk.W)
        clear_int = config.get('clear_interval', 0) if config else 0
        self.clear_interval_var = tk.StringVar(value=str(clear_int))
        self.clear_interval_entry = ttk.Entry(self.dialog, textvariable=self.clear_interval_var, width=30)
        self.clear_interval_entry.grid(row=8, column=1, padx=10, pady=5)
        
        # 保存初始值标签引用（已在上面创建，这里不需要重复创建）
        
        # 按钮
        self.btn_frame = ttk.Frame(self.dialog)
        self.btn_frame.grid(row=9, column=0, columnspan=2, pady=20)
        
        ttk.Button(self.btn_frame, text=t('button_ok'), command=self.ok_clicked).pack(side=tk.LEFT, padx=10)
        ttk.Button(self.btn_frame, text=t('button_cancel'), command=self.cancel_clicked).pack(side=tk.LEFT, padx=10)
        
        # 更新提示文本和字符串长度输入框显示的函数
        def update_help_text():
            # 确保所有控件都已创建
            if not hasattr(self, 'auto_write_check') or not hasattr(self, 'write_value_entry') or \
               not hasattr(self, 'write_interval_entry') or not hasattr(self, 'auto_clear_check') or \
               not hasattr(self, 'clear_interval_entry') or not hasattr(self, 'btn_frame'):
                return  # 如果控件还没创建，直接返回
            
            display_type = self.display_type_var.get()
            if display_type == t('data_type_string'):
                self.help_label.config(text=t('help_string'))
                # 显示字符串长度输入框
                self.string_length_label.grid(row=2, column=0, padx=10, pady=10, sticky=tk.W)
                self.string_length_entry.grid(row=2, column=1, padx=10, pady=10, sticky=tk.W)
                # 调整初始值输入框的位置
                self.initial_value_label.grid(row=3, column=0, padx=10, pady=10, sticky=tk.W)
                self.initial_value_entry.grid(row=3, column=1, padx=10, pady=10)
                self.help_label.grid(row=4, column=1, padx=10, pady=0, sticky=tk.W)
                # 调整后续控件的位置
                self.auto_write_check.grid(row=5, column=0, columnspan=2, padx=10, pady=5, sticky=tk.W)
                self.write_value_label.grid(row=6, column=0, padx=10, pady=5, sticky=tk.W)
                self.write_value_entry.grid(row=6, column=1, padx=10, pady=5)
                self.write_interval_label.grid(row=7, column=0, padx=10, pady=5, sticky=tk.W)
                self.write_interval_entry.grid(row=7, column=1, padx=10, pady=5)
                self.auto_clear_check.grid(row=8, column=0, columnspan=2, padx=10, pady=5, sticky=tk.W)
                self.clear_interval_label.grid(row=9, column=0, padx=10, pady=5, sticky=tk.W)
                self.clear_interval_entry.grid(row=9, column=1, padx=10, pady=5)
                self.btn_frame.grid(row=10, column=0, columnspan=2, pady=20)
            else:
                # 隐藏字符串长度输入框
                self.string_length_label.grid_remove()
                self.string_length_entry.grid_remove()
                # 恢复初始值输入框的位置
                self.initial_value_label.grid(row=2, column=0, padx=10, pady=10, sticky=tk.W)
                self.initial_value_entry.grid(row=2, column=1, padx=10, pady=10)
                if display_type == t('data_type_float'):
                    self.help_label.config(text=t('help_float'))
                elif display_type == t('data_type_boolean'):
                    self.help_label.config(text=t('help_boolean'))
                else:  # 整数
                    self.help_label.config(text=t('help_integer'))
                self.help_label.grid(row=3, column=1, padx=10, pady=0, sticky=tk.W)
                # 恢复后续控件的位置
                self.auto_write_check.grid(row=4, column=0, columnspan=2, padx=10, pady=5, sticky=tk.W)
                self.write_value_label.grid(row=5, column=0, padx=10, pady=5, sticky=tk.W)
                self.write_value_entry.grid(row=5, column=1, padx=10, pady=5)
                self.write_interval_label.grid(row=6, column=0, padx=10, pady=5, sticky=tk.W)
                self.write_interval_entry.grid(row=6, column=1, padx=10, pady=5)
                self.auto_clear_check.grid(row=7, column=0, columnspan=2, padx=10, pady=5, sticky=tk.W)
                self.clear_interval_label.grid(row=8, column=0, padx=10, pady=5, sticky=tk.W)
                self.clear_interval_entry.grid(row=8, column=1, padx=10, pady=5)
                self.btn_frame.grid(row=9, column=0, columnspan=2, pady=20)
        
        # 初始化提示文本（在设置trace之前）
        update_help_text()
        
        # 监听地址和数据类型变化，更新提示
        def on_address_change(*args):
            update_help_text()
        
        def on_display_type_change(*args):
            update_help_text()
        
        # 在控件创建后再设置trace，避免立即触发
        self.address_var.trace('w', on_address_change)
        self.display_type_var.trace('w', on_display_type_change)
        
        # 居中显示
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (self.dialog.winfo_width() // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (self.dialog.winfo_height() // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # 等待对话框关闭
        self.dialog.wait_window()
    
    def ok_clicked(self):
        """确定按钮"""
        address = self.address_var.get().strip()
        if not address:
            messagebox.showerror(t('error'), t('error_invalid_address'))
            return
        
        # 获取用户选择的数据类型（用于显示和转换）
        display_type = self.display_type_var.get()
        
        # 如果数据类型是字符串，需要确保地址中包含长度
        if display_type == t('data_type_string'):
            # 检查地址中是否已经有长度
            import re
            match = re.search(r'DB(\d+)\.(DBB|DBS)(\d+)(?:\[(\d+)\])?', address, re.IGNORECASE)
            if match:
                length_str = match.group(4)
                if not length_str:
                    # 如果没有长度，从输入框获取
                    try:
                        string_length = int(self.string_length_var.get().strip())
                        if string_length <= 0:
                            messagebox.showerror(t('error'), t('error_string_length_required'))
                            return
                        # 将长度添加到地址中
                        address = re.sub(r'(DBB\d+)(\[.*?\])?', rf'\1[{string_length}]', address, flags=re.IGNORECASE)
                        address = re.sub(r'(DBS\d+)(\[.*?\])?', rf'\1[{string_length}]', address, flags=re.IGNORECASE)
                    except ValueError:
                        messagebox.showerror(t('error'), t('error_string_length_invalid'))
                        return
        
        if not AddressParser.validate(address):
            messagebox.showerror(t('error'), f"{t('error_invalid_address')}: {address}")
            return
        
        # 解析地址以确定数据类型
        parsed = AddressParser.parse(address)
        if not parsed:
            messagebox.showerror(t('error'), f"{t('error_invalid_address')}: {address}")
            return
        
        _, _, data_type, data_length = parsed
        
        # 初始值（可选，根据显示数据类型解析）
        initial_value = None
        initial_str = self.initial_value_var.get().strip()
        
        if initial_str:  # 如果输入了值
            try:
                if display_type == t('data_type_string'):  # 字符串
                    initial_value = initial_str  # 字符串直接使用
                elif display_type == t('data_type_float'):  # 浮点数
                    initial_value = float(initial_str)
                elif display_type == t('data_type_boolean'):  # 布尔值
                    # 支持多种输入：0/1, true/false, True/False
                    lower_str = initial_str.lower()
                    if lower_str in ('0', 'false', t('no').lower(), 'n', 'no'):
                        initial_value = False
                    elif lower_str in ('1', 'true', t('yes').lower(), 'y', 'yes'):
                        initial_value = True
                    else:
                        raise ValueError(t('error_must_be_boolean'))
                else:  # 整数
                    # 根据地址类型验证范围
                    if data_type == 'B':  # 字节
                        val = int(initial_str)
                        if val < 0 or val > 255:
                            raise ValueError(t('error_byte_range'))
                        initial_value = val
                    elif data_type == 'W':  # 字
                        val = int(initial_str)
                        if val < 0 or val > 65535:
                            raise ValueError(t('error_word_range'))
                        initial_value = val
                    else:  # 其他整数类型
                        initial_value = int(initial_str)
            except ValueError as e:
                error_msg = str(e)
                if error_msg not in (t('error_must_be_boolean'), t('error_byte_range'), t('error_word_range')):
                    error_msg = t('error_must_be_valid_type', display_type=display_type)
                messagebox.showerror(t('error'), t('error_initial_value_invalid', error_msg=error_msg))
                return
        else:  # 如果为空，根据类型设置默认值
            if display_type == t('data_type_string'):  # 字符串默认为空字符串
                initial_value = ""
            elif display_type == t('data_type_boolean'):  # 布尔默认为False
                initial_value = False
            else:  # 其他类型默认为0
                initial_value = 0
        
        config = {
            'auto_write': self.auto_write_var.get(),
            'auto_clear': self.auto_clear_var.get(),
            'display_type': display_type  # 保存显示类型
        }
        
        # 如果数据类型是字符串，保存字符串长度
        if display_type == t('data_type_string'):
            try:
                config['string_length'] = int(self.string_length_var.get().strip())
            except ValueError:
                # 如果无法解析，使用地址解析出的长度
                config['string_length'] = data_length
        
        if config['auto_write']:
            try:
                write_val_str = self.write_value_var.get().strip()
                if write_val_str:
                    if display_type == t('data_type_string'):  # 字符串
                        config['write_value'] = write_val_str
                    elif display_type == t('data_type_float'):  # 浮点数
                        config['write_value'] = float(write_val_str)
                    elif display_type == t('data_type_boolean'):  # 布尔值
                        lower_str = write_val_str.lower()
                        if lower_str in ('0', 'false', t('no').lower(), 'n', 'no'):
                            config['write_value'] = False
                        elif lower_str in ('1', 'true', t('yes').lower(), 'y', 'yes'):
                            config['write_value'] = True
                        else:
                            raise ValueError(t('error_must_be_boolean'))
                    else:  # 整数
                        # 根据地址类型验证范围
                        if data_type == 'B':  # 字节
                            val = int(write_val_str)
                            if val < 0 or val > 255:
                                raise ValueError(t('error_byte_range'))
                            config['write_value'] = val
                        elif data_type == 'W':  # 字
                            val = int(write_val_str)
                            if val < 0 or val > 65535:
                                raise ValueError(t('error_word_range'))
                            config['write_value'] = val
                        else:  # 其他整数类型
                            config['write_value'] = int(write_val_str)
                else:
                    # 如果为空，根据类型设置默认值
                    if display_type == t('data_type_string'):
                        config['write_value'] = ""
                    elif display_type == t('data_type_boolean'):
                        config['write_value'] = False
                    else:
                        config['write_value'] = 0
                
                # 验证写入间隔
                write_interval_str = self.write_interval_var.get().strip()
                if write_interval_str:
                    config['write_interval'] = int(write_interval_str)
                    if config['write_interval'] < 0:
                        raise ValueError(t('error_write_interval_negative'))
                else:
                    config['write_interval'] = 0
            except ValueError as e:
                error_msg = str(e)
                if error_msg not in (t('error_must_be_boolean'), t('error_byte_range'), t('error_word_range'), t('error_write_interval_negative')):
                    error_msg = t('error_must_be_valid_type', display_type=display_type)
                messagebox.showerror(t('error'), t('error_write_value_invalid', error_msg=error_msg))
                return
        
        if config['auto_clear']:
            try:
                config['clear_interval'] = int(self.clear_interval_var.get()) if self.clear_interval_var.get() else 0
            except ValueError:
                messagebox.showerror(t('error'), t('error_clear_interval_invalid'))
                return
        
        self.result = (address, initial_value, config)
        self.dialog.destroy()
    
    def cancel_clicked(self):
        """取消按钮"""
        self.dialog.destroy()


def main():
    """主函数"""
    root = tk.Tk()
    app = PLCSimulatorGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()

