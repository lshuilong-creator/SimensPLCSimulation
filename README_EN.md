# Siemens PLC Simulator

A Siemens PLC slave simulator based on the snap7 library, supporting read/write operations identical to real PLC environments.

## Features

- ✅ Supports standard Siemens PLC address formats (e.g., DB13.DBD690)
- ✅ Automatic address parsing (block number, start address, data type)
- ✅ Supports multiple data types: bit, byte, word, double word (integer/float), string
- ✅ Supports manual address addition with initial values
- ✅ Supports scheduled automatic writing of specified values
- ✅ Supports scheduled automatic clearing
- ✅ Automatic configuration save and load
- ✅ WinForm-style GUI interface
- ✅ Can be packaged into an exe file

## Supported Address Formats

- **DB Block Addresses**:
  - `DB<block_number>.DBX<start_address>` - Bit address (e.g., DB1.DBX0)
  - `DB<block_number>.DBB<start_address>` - Byte address (e.g., DB1.DBB0)
  - `DB<block_number>.DBW<start_address>` - Word address (e.g., DB1.DBW0)
  - `DB<block_number>.DBD<start_address>` - Double word address/float (e.g., DB13.DBD66, supports integers and floats)
  - `DB<block_number>.DBB<start_address>[length]` - String address (e.g., DB13.DBB0[20] represents a 20-byte string)
  - `DB<block_number>.DBS<start_address>[length]` - String address (e.g., DB13.DBS0[20] represents a 20-byte string)

**Note**:
- DBD type supports both integers and floats, the program will automatically identify
- String type can use `DBB[length]` or `DBS[length]` format, length must be specified (e.g., DB13.DBB0[20]). If not specified, defaults to 20 bytes

## Installation

```bash
pip install -r requirements.txt
```

## Running the Program

```bash
python main.py
```

Or use the provided build script:

```bash
python build.py
```

The packaged exe file will be located in the `dist` directory.

## Usage Instructions

### 1. Start Server

1. Set the server port (default: 102)
2. Set Rack and Slot (default: 0 and 1)
3. Click the "Start Server" button

### 2. Add Address

1. Click the "Add Address" button
2. Enter the address (e.g., DB13.DBD690 or DB13.DBB0[20])
3. Set initial value:
   - Integer type: Enter a number directly (e.g., 123)
   - Float type (DBD): Enter a number (e.g., 3.14 or 123)
   - String type (DBS): Enter a string (e.g., Hello World)
4. Optional: Configure automatic write or automatic clear
5. Click "OK"

### 3. Edit Address

1. Select the address to edit from the address list
2. Click the "Edit Address" button
3. Modify the configuration and click "OK"

### 4. Manual Write

1. Select the address to write from the address list
2. Click the "Manual Write" button
3. Enter the value to write according to the data type:
   - Integer type: Enter an integer (e.g., 123)
   - Float type (DBD): Enter a number (e.g., 3.14)
   - String type (DBS): Enter a string (e.g., Hello World)
4. Click "OK"

### 5. Save Configuration

Click the "Save Config" button. The configuration will be saved to the `plc_config.json` file and will be automatically loaded the next time the program starts.

## Configuration File

Configuration file `plc_config.json` format:

```json
{
  "server_port": 102,
  "rack": 0,
  "slot": 1,
  "addresses": [
    {
      "address": "DB13.DBD690",
      "default_value": 100,
      "auto_write": false,
      "write_interval": 0,
      "write_value": null,
      "auto_clear": false,
      "clear_interval": 0
    }
  ]
}
```

## Important Notes

1. Ensure port 102 is not occupied
2. Address format must strictly follow the `DB<block_number>.<data_type><start_address>` format
3. Data types:
   - DBX (bit): Boolean value
   - DBB (byte): Integer from 0-255
   - DBW (word): Integer from 0-65535
   - DBD (double word): Integer or float (IEEE 754 single precision)
   - DBS (string): UTF-8 encoded string, length must be specified (e.g., DB13.DBB0[20])
4. Scheduled write and clear functions only take effect after the server is running
5. String type uses UTF-8 encoding. If the string length is less than the specified length, it will be automatically padded with 0
6. Floats use IEEE 754 single precision format (4 bytes), compatible with Siemens PLC REAL type

## Tech Stack

- Python 3.7+
- snap7 - PLC communication library
- tkinter - GUI interface
- PyInstaller - Packaging tool (for exe generation)

## License

MIT License

