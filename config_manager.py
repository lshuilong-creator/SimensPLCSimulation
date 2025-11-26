"""
配置管理模块
负责保存和加载配置到JSON文件
"""
import json
import os
from typing import List, Dict, Any


class ConfigManager:
    """配置管理器"""
    
    CONFIG_FILE = "plc_config.json"
    
    @staticmethod
    def load_config() -> Dict[str, Any]:
        """加载配置"""
        if not os.path.exists(ConfigManager.CONFIG_FILE):
            return {
                "addresses": [],
                "server_port": 102,
                "rack": 0,
                "slot": 1
            }
        
        try:
            with open(ConfigManager.CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载配置失败: {e}")
            return {
                "addresses": [],
                "server_port": 102,
                "rack": 0,
                "slot": 1
            }
    
    @staticmethod
    def save_config(config: Dict[str, Any]) -> bool:
        """保存配置"""
        try:
            with open(ConfigManager.CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存配置失败: {e}")
            return False
    
    @staticmethod
    def add_address(address: str, initial_value: Any = 0, 
                   auto_write: bool = False, 
                   write_interval: int = 0,
                   write_value: Any = None,
                   auto_clear: bool = False,
                   clear_interval: int = 0) -> Dict[str, Any]:
        """创建地址配置项"""
        return {
            "address": address,
            "initial_value": initial_value,  # 保存初始值
            "auto_write": auto_write,
            "write_interval": write_interval,  # 秒
            "write_value": write_value,
            "auto_clear": auto_clear,
            "clear_interval": clear_interval,  # 秒
            "last_write_time": None,
            "last_clear_time": None
        }

