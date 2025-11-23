# Connect to Coral Dev Board Mini

This project provides Python code to connect to a Coral Dev Board Mini from your laptop. It primarily uses SSH over the USB Gadget interface (the default way the board communicates via the OTG port).

## Prerequisites

1.  **Hardware Connection**: Connect your laptop to the board's **USB-C OTG port** (the one next to the HDMI port on the Mini, or simply the data port if labeled).
2.  **Drivers**: Ensure your OS recognizes the device as a USB Ethernet/Gadget device.
3.  **Mendel Development Tool (MDT)**: It is highly recommended to install `mdt` first to generate SSH keys.

### Install MDT (Recommended)

Run this in your terminal to install the official tool:

```bash
pip3 install --user mendel-development-tool
```

Then check if your board is detected:

```bash
mdt devices
```

This process will automatically generate SSH keys in `~/.config/mdt/keys/mdt.key`.

## WSL2 Setup (Windows Users)

If you are running this inside **WSL2**, USB devices are **not** passed through to Linux by default. You will see a connection timeout.

1.  **Install usbipd-win** on Windows: [https://github.com/dorssel/usbipd-win](https://github.com/dorssel/usbipd-win)
2.  Open a **Windows PowerShell** (Admin) and list devices:
    ```powershell
    usbipd list
    ```
3.  Find your Coral board (look for VID `1a6e` or "Global Unichip").
4.  Bind and attach it to WSL:
    ```powershell
    usbipd bind --busid <BUSID>
    usbipd attach --wsl --busid <BUSID>
    ```
5.  Verify in WSL:
    ```bash
    ip addr
    ```
    You should see a new interface (often `eth1` or `usb0`) with IP `192.168.100.x`.

## Usage

### Option A: Automated Setup (Recommended)

We have provided a script that automatically creates a virtual environment, installs dependencies, and runs the code.

```bash
./setup_and_run.sh
```

### Option B: Manual Setup

#### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

#### 2. Run the Connection Script

This script detects the board (assuming default IP `192.168.100.2`) and runs some diagnostic commands.

```bash
python3 example_usage.py
```

### 3. Using the Library

You can use `coral_connector.py` in your own code:

```python
from coral_connector import CoralBoard

# Connect using MDT keys (default)
with CoralBoard() as board:
    board.execute_command('echo "Hello Coral"')

# Connect using password (default 'mendel')
# with CoralBoard(password='mendel') as board:
#     board.execute_command('ls')
```

## Troubleshooting

### Device Not Showing in Windows (`usbipd list`)
If you run `usbipd list` and **do not** see "Global Unichip Corp", "Google", or a device with VID `1a6e`:

1.  **Check your Cable**: This is the #1 cause. Many USB-C cables are **charging only**. You MUST use a data-capable cable.
2.  **Check the Port**: On the Coral Dev Board Mini, use the USB-C port labeled **OTG** (the one next to the HDMI/Audio jack usually), NOT the power-only port if there is a separate one (Mini has two USB-C, one is for power/data OTG, one is purely power).
    - *Correction*: The Dev Board Mini has a USB-C port for power and data (OTG). Ensure it's connected to your PC.
3.  **Drivers**: You might need the Windows drivers.
    - Install the [CP210x USB to UART Bridge VCP Drivers](https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers) if you are trying to use serial console, but for the default "Gadget" mode, Windows usually detects it as a generic RNDIS or CDC Composite device.

### Connection Timed Out (Linux/WSL)
-   **Firewall**: Ensure your Windows Firewall isn't blocking the connection created by the USB gadget network adapter.
-   **IP Address**: The default is `192.168.100.2`. If you changed it, update the Python script.

## Advanced: Serial Console

If you cannot connect via Network/SSH, you may need a dedicated USB-to-TTL serial cable connected to the GPIO headers, as the Mini does not expose a full serial console over the main USB-C ports by default in the same way the original Dev Board did (which had a dedicated micro-USB console port).

## PowerUp 4.0 Integration

This project includes support for controlling a **PowerUp 4.0** paper airplane module via Bluetooth Low Energy (BLE).

### 1. The Driver

The file `powerup_driver.py` contains a Python class `PowerUpPlane` to control the device.

- **Features**: Scan, Connect, Discover Services, Activate Motors (100% Ramp Up).
- **Usage**:
  ```bash
  python3 powerup_driver.py
  ```
  This will scan for the device, connect, print services (to help you verify UUIDs), and allow you to type `fly` to test the motors.

### 2. Running on the Coral Board

Since the Coral Dev Board Mini has Bluetooth, you can run the driver directly on the board.

1.  **Deploy the script**:
    Run the deployment script from your laptop:
    ```bash
    python3 deploy_powerup.py
    ```
    This will upload `powerup_driver.py` to the board and attempt to install the `bleak` library.

2.  **Run on the board**:
    SSH into the board (or use `mdt shell`) and run:
    ```bash
    python3 powerup_driver.py
    ```

**Note**: You may need to update the `POWERUP_SERVICE_UUID` and `POWERUP_CHAR_WRITE_UUID` variables in `powerup_driver.py` if they differ from the defaults (PowerUp 4.0 UUIDs are not publicly documented, so use the discovery mode output to find them).


