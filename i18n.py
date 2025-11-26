"""
多语言支持模块
Internationalization (i18n) support module
"""
from typing import Dict

# 语言字典
LANGUAGES: Dict[str, Dict[str, str]] = {
    'zh_CN': {
        # 窗口标题
        'window_title': '西门子PLC仿真从站V1.0',
        
        # 服务器控制
        'server_port': '服务器端口:',
        'rack': 'Rack:',
        'slot': 'Slot:',
        'start_server': '启动服务器',
        'stop_server': '停止服务器',
        'status': '状态:',
        'status_not_started': '未启动',
        'status_running': '运行中',
        'status_stopped': '已停止',
        'status_running_port': '运行中 (端口:{port})',
        
        # 地址管理
        'address_management': '地址管理',
        'add_address': '添加地址',
        'edit_address': '编辑地址',
        'delete_address': '删除地址',
        'manual_write': '手动写入',
        'refresh_list': '刷新列表',
        'save_config': '保存配置',
        
        # 表格列
        'column_address': '地址',
        'column_current_value': '当前值',
        'column_auto_write': '自动写入',
        'column_write_value': '写入值',
        'column_write_interval': '写入间隔(秒)',
        'column_auto_clear': '自动清零',
        'column_clear_interval': '清零间隔(秒)',
        
        # 地址对话框
        'dialog_add_address': '添加地址',
        'dialog_edit_address': '编辑地址',
        'label_address': '地址 (如: DB13.DBD690):',
        'label_data_type': '数据类型:',
        'label_string_length': '字符串长度(字节):',
        'label_initial_value': '初始值(可选):',
        'label_write_value': '写入值:',
        'label_write_interval': '写入间隔(秒):',
        'label_clear_interval': '清零间隔(秒):',
        'check_auto_write': '自动写入',
        'check_auto_clear': '自动清零',
        'button_ok': '确定',
        'button_cancel': '取消',
        
        # 数据类型
        'data_type_integer': '整数',
        'data_type_float': '浮点',
        'data_type_string': '字符串',
        'data_type_boolean': '布尔',
        
        # 帮助文本
        'help_integer': '(整数，留空为0)',
        'help_float': '(浮点数，如: 3.14)',
        'help_string': '(字符串，如: Hello World)',
        'help_boolean': '(布尔值，如: 0/1 或 true/false)',
        'help_general': '(整数/浮点数/字符串，留空为0)',
        
        # 消息框
        'error': '错误',
        'info': '信息',
        'success': '成功',
        'confirm': '确认',
        'error_invalid_port': '端口、Rack和Slot必须是数字',
        'error_server_start_failed': '服务器启动失败',
        'error_no_address_selected': '请先选择要操作的地址',
        'error_invalid_address': '无效的地址格式',
        'error_invalid_value': '无效的值',
        'error_string_length_required': '字符串长度必须大于0',
        'error_string_length_invalid': '字符串长度必须是有效的数字',
        'info_address_added': '地址添加成功',
        'info_address_updated': '地址更新成功',
        'info_address_deleted': '地址删除成功',
        'info_config_saved': '配置保存成功',
        'info_write_success': '写入成功',
        'confirm_delete': '确定要删除选中的地址吗？',
        'error_write_failed': '写入失败',
        'error_save_config_failed': '保存配置失败',
        'error_initial_value_invalid': '初始值{error_msg}',
        'error_write_value_invalid': '写入值{error_msg}',
        'error_clear_interval_invalid': '清零间隔必须是数字',
        'error_write_interval_negative': '写入间隔不能为负数',
        'error_must_be_boolean': '必须是 0/1 或 true/false',
        'error_byte_range': '字节值必须在 0-255 之间',
        'error_word_range': '字值必须在 0-65535 之间',
        'error_enter_valid_type': '请输入有效的{display_type}',
        'error_must_be_valid_type': '必须是有效的{display_type}',
        'prompt_write_string': '请输入要写入 {address} 的字符串:',
        'prompt_write_float': '请输入要写入 {address} 的浮点数:',
        'prompt_write_boolean': '请输入要写入 {address} 的布尔值(0/1 或 true/false):',
        'prompt_write_integer': '请输入要写入 {address} 的整数值:',
        'yes': '是',
        'no': '否',
        'refresh_address_list_error': '刷新地址列表错误',
        
        # 状态栏
        'status_bar_text': '开发者: 阿龙  联系方式: myitcareer@qq.com  欢迎交流学习！',
        
        # 语言切换
        'language': '语言',
        'language_chinese': '中文',
        'language_english': 'English',
    },
    'en_US': {
        # Window title
        'window_title': 'Siemens PLC Simulator V1.0',
        
        # Server control
        'server_port': 'Server Port:',
        'rack': 'Rack:',
        'slot': 'Slot:',
        'start_server': 'Start Server',
        'stop_server': 'Stop Server',
        'status': 'Status:',
        'status_not_started': 'Not Started',
        'status_running': 'Running',
        'status_stopped': 'Stopped',
        'status_running_port': 'Running (Port:{port})',
        
        # Address management
        'address_management': 'Address Management',
        'add_address': 'Add Address',
        'edit_address': 'Edit Address',
        'delete_address': 'Delete Address',
        'manual_write': 'Manual Write',
        'refresh_list': 'Refresh List',
        'save_config': 'Save Config',
        
        # Table columns
        'column_address': 'Address',
        'column_current_value': 'Current Value',
        'column_auto_write': 'Auto Write',
        'column_write_value': 'Write Value',
        'column_write_interval': 'Write Interval(s)',
        'column_auto_clear': 'Auto Clear',
        'column_clear_interval': 'Clear Interval(s)',
        
        # Address dialog
        'dialog_add_address': 'Add Address',
        'dialog_edit_address': 'Edit Address',
        'label_address': 'Address (e.g.: DB13.DBD690):',
        'label_data_type': 'Data Type:',
        'label_string_length': 'String Length (bytes):',
        'label_initial_value': 'Initial Value (optional):',
        'label_write_value': 'Write Value:',
        'label_write_interval': 'Write Interval (seconds):',
        'label_clear_interval': 'Clear Interval (seconds):',
        'check_auto_write': 'Auto Write',
        'check_auto_clear': 'Auto Clear',
        'button_ok': 'OK',
        'button_cancel': 'Cancel',
        
        # Data types
        'data_type_integer': 'Integer',
        'data_type_float': 'Float',
        'data_type_string': 'String',
        'data_type_boolean': 'Boolean',
        
        # Help text
        'help_integer': '(Integer, leave empty for 0)',
        'help_float': '(Float, e.g.: 3.14)',
        'help_string': '(String, e.g.: Hello World)',
        'help_boolean': '(Boolean, e.g.: 0/1 or true/false)',
        'help_general': '(Integer/Float/String, leave empty for 0)',
        
        # Message boxes
        'error': 'Error',
        'info': 'Information',
        'success': 'Success',
        'confirm': 'Confirm',
        'error_invalid_port': 'Port, Rack and Slot must be numbers',
        'error_server_start_failed': 'Server start failed',
        'error_no_address_selected': 'Please select an address first',
        'error_invalid_address': 'Invalid address format',
        'error_invalid_value': 'Invalid value',
        'error_string_length_required': 'String length must be greater than 0',
        'error_string_length_invalid': 'String length must be a valid number',
        'info_address_added': 'Address added successfully',
        'info_address_updated': 'Address updated successfully',
        'info_address_deleted': 'Address deleted successfully',
        'info_config_saved': 'Config saved successfully',
        'info_write_success': 'Write successful',
        'confirm_delete': 'Are you sure you want to delete the selected address?',
        'error_write_failed': 'Write failed',
        'error_save_config_failed': 'Failed to save config',
        'error_initial_value_invalid': 'Initial value {error_msg}',
        'error_write_value_invalid': 'Write value {error_msg}',
        'error_clear_interval_invalid': 'Clear interval must be a number',
        'error_write_interval_negative': 'Write interval cannot be negative',
        'error_must_be_boolean': 'Must be 0/1 or true/false',
        'error_byte_range': 'Byte value must be between 0-255',
        'error_word_range': 'Word value must be between 0-65535',
        'error_enter_valid_type': 'Please enter a valid {display_type}',
        'error_must_be_valid_type': 'Must be a valid {display_type}',
        'prompt_write_string': 'Please enter the string to write to {address}:',
        'prompt_write_float': 'Please enter the float to write to {address}:',
        'prompt_write_boolean': 'Please enter the boolean value (0/1 or true/false) to write to {address}:',
        'prompt_write_integer': 'Please enter the integer value to write to {address}:',
        'yes': 'Yes',
        'no': 'No',
        'refresh_address_list_error': 'Error refreshing address list',
        
        # Status bar
        'status_bar_text': 'Developer: Alen  Contact: myitcareer@qq.com  Welcome to communicate!',
        
        # Language switch
        'language': 'Language',
        'language_chinese': '中文',
        'language_english': 'English',
    }
}

# 当前语言（默认中文）
_current_language = 'zh_CN'


def set_language(lang: str):
    """设置当前语言"""
    global _current_language
    if lang in LANGUAGES:
        _current_language = lang
    else:
        _current_language = 'zh_CN'  # 默认中文


def get_language() -> str:
    """获取当前语言"""
    return _current_language


def t(key: str, **kwargs) -> str:
    """
    翻译函数
    Translate function
    
    Args:
        key: 翻译键
        **kwargs: 格式化参数
        
    Returns:
        翻译后的文本
    """
    translations = LANGUAGES.get(_current_language, LANGUAGES['zh_CN'])
    text = translations.get(key, key)
    
    # 如果有格式化参数，进行格式化
    if kwargs:
        try:
            text = text.format(**kwargs)
        except KeyError:
            pass  # 如果格式化失败，返回原文本
    
    return text


def get_available_languages() -> list:
    """获取可用语言列表"""
    return list(LANGUAGES.keys())

