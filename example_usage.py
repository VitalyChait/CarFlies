from coral_connector import CoralBoard
import time
import sys
import platform
import subprocess
import socket

def is_wsl():
    try:
        with open('/proc/version', 'r') as f:
            return 'microsoft' in f.read().lower()
    except:
        return False

def check_connection(ip, port=22, timeout=2):
    try:
        sock = socket.create_connection((ip, port), timeout=timeout)
        sock.close()
        return True
    except:
        return False

def main():
    print("Coral Dev Board Mini Connection Tool")
    print("------------------------------------")
    
    target_ip = '192.168.100.2'
    
    # Pre-flight check for connectivity
    print(f"Checking network reachability for {target_ip}...")
    if not check_connection(target_ip):
        print(f"\n[!] Cannot reach {target_ip} on port 22.")
        
        if is_wsl():
            print("\n--- WSL2 DETECTED ---")
            print("You seem to be running in WSL2. USB devices are NOT visible to WSL by default.")
            print("You must manually attach the device from Windows using 'usbipd'.")
            print("\nSteps to fix:")
            print("1. Open Windows PowerShell as Administrator.")
            print("2. Run: usbipd list")
            print("3. Find the 'Global Unichip Corp.' or 'Google' device (VID 1a6e).")
            print("   (If you do not see it, check your cable! It must be a DATA cable, not just power.)")
            print("4. Run: usbipd bind --busid <BUSID>")
            print("5. Run: usbipd attach --wsl --busid <BUSID>")
            print("\nAfter attaching, run 'ip addr' inside WSL to see if a new interface (e.g., eth1/usb0) appears.")
        else:
            print("\nTroubleshooting:")
            print("1. Check USB-C cable connection (use the OTG port).")
            print("2. Ensure the board is powered on.")
            print("3. Check if a network interface (usb0) exists with 'ip addr'.")
        
        sys.exit(1)

    # Defaults: IP=192.168.100.2, User=mendel, Key=~/.config/mdt/keys/mdt.key
    # If you need password auth explicitly: board = CoralBoard(password='mendel')
    board = CoralBoard()
    
    if board.connect():
        try:
            print("\n--- System Info ---")
            board.execute_command('cat /etc/mendel_version')
            board.execute_command('uname -a')
            
            print("\n--- Edge TPU Status ---")
            # Check if the Apex device (Edge TPU) is present
            out, err = board.execute_command('ls -l /dev/apex_0')
            if "No such file" in err:
                print("WARNING: Edge TPU device not found!")
            else:
                print("Edge TPU device detected.")

            print("\n--- Thermal Status ---")
            # Read temperature (value is usually in millidegrees Celsius)
            out, _ = board.execute_command('cat /sys/class/thermal/thermal_zone0/temp')
            if out and out.isdigit():
                temp_c = int(out) / 1000.0
                print(f"CPU Temperature: {temp_c:.1f}°C")
                
            print("\n--- Memory Usage ---")
            board.execute_command('free -h')

        finally:
            board.close()
    else:
        print("\nFailed to connect via SSH even though port was open.")
        print("1. Check SSH keys in ~/.config/mdt/keys/")
        print("2. Try password auth: CoralBoard(password='mendel')")

if __name__ == "__main__":
    main()
