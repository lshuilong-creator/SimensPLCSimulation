"""
地址解析模块
支持解析西门子PLC地址格式，如：DB13.DBD690
"""
import re
from typing import Tuple, Optional


class AddressParser:
    """地址解析器"""
    
    # 地址格式正则表达式
    # 支持格式：DB块号.数据类型起始地址[长度]（字符串可指定长度）
    # 数据类型：DBX(位), DBB(字节), DBW(字), DBD(双字/浮点数), DBS(字符串)
    ADDRESS_PATTERN = re.compile(
        r'DB(\d+)\.(DBX|DBB|DBW|DBD|DBS)(\d+)(?:\[(\d+)\])?',
        re.IGNORECASE
    )
    
    @staticmethod
    def parse(address: str) -> Optional[Tuple[int, int, str, int]]:
        """
        解析地址字符串
        
        Args:
            address: 地址字符串，如 "DB13.DBD690" 或 "DB13.DBB0[20]" (字符串)
            
        Returns:
            (块号, 起始地址, 数据类型, 数据长度) 或 None
            数据类型: 'X'(位), 'B'(字节), 'W'(字), 'D'(双字/浮点数), 'S'(字符串)
            数据长度: 1(位), 1(字节), 2(字), 4(双字/浮点数), N(字符串长度)
        """
        match = AddressParser.ADDRESS_PATTERN.match(address.strip())
        if not match:
            return None
        
        block_num = int(match.group(1))
        data_type = match.group(2).upper()
        start_address = int(match.group(3))
        length_str = match.group(4)  # 可选的长度（用于字符串）
        
        # 数据类型映射
        type_map = {
            'DBX': ('X', 1),  # 位，1字节
            'DBB': ('B', 1),  # 字节
            'DBW': ('W', 2),  # 字
            'DBD': ('D', 4),  # 双字/浮点数
            'DBS': ('S', None)  # 字符串，长度需要指定
        }
        
        if data_type not in type_map:
            return None
        
        data_type_code, default_length = type_map[data_type]
        
        # 如果指定了长度参数，且是DBB类型，则视为字符串
        if length_str and data_type == 'DBB':
            data_type_code = 'S'  # 将DBB[长度]视为字符串
            data_length = int(length_str)
        # 字符串类型需要指定长度
        elif data_type_code == 'S':
            if length_str:
                data_length = int(length_str)
            else:
                # 默认字符串长度为20字节
                data_length = 20
        else:
            data_length = default_length
        
        return (block_num, start_address, data_type_code, data_length)
    
    @staticmethod
    def validate(address: str) -> bool:
        """验证地址格式是否正确"""
        return AddressParser.parse(address) is not None
    
    @staticmethod
    def get_byte_address(block_num: int, start_address: int, data_type: str) -> int:
        """
        获取字节地址
        
        Args:
            block_num: 块号
            start_address: 起始地址（根据数据类型）
            data_type: 数据类型 'X', 'B', 'W', 'D'
            
        Returns:
            字节地址
        """
        if data_type == 'W':
            return start_address * 2
        elif data_type == 'D':
            return start_address * 4
        elif data_type == 'X':
            # 位地址：DBX0.0 = 字节0位0, DBX0.1 = 字节0位1, DBX1.0 = 字节1位0
            return start_address // 8
        else:  # 'B'
            return start_address
    
    @staticmethod
    def get_bit_offset(start_address: int, data_type: str) -> int:
        """
        获取位偏移（仅用于位数据类型）
        
        Args:
            start_address: 起始地址
            data_type: 数据类型
            
        Returns:
            位偏移 (0-7)
        """
        if data_type == 'X':
            return start_address % 8
        return 0

