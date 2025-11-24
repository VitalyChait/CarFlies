import asyncio
from bleak import BleakScanner, BleakClient
import sys

# NOTE: These UUIDs are placeholders (often used in PowerUp 3.0).
# Run this script to discover the actual UUIDs for your PowerUp 4.0 device.
# You may need to update these values.
POWERUP_SERVICE_UUID = "0000dfb0-0000-1000-8000-00805f9b34fb"
POWERUP_CHAR_WRITE_UUID = "0000dfb1-0000-1000-8000-00805f9b34fb"

class PowerUpPlane:
    def __init__(self, address=None, name_filter="PowerUp"):
        self.address = address
        self.name_filter = name_filter
        self.client = None
        self.write_uuid = POWERUP_CHAR_WRITE_UUID
        self.candidate_uuids = []
        self.command_format = "2bytes" # default
        
    async def scan(self):
        """Scans for a device matching name_filter."""
        print(f"Scanning for devices with name containing '{self.name_filter}'...")
        devices = await BleakScanner.discover()
        for d in devices:
            print(f"Found: {d.name} ({d.address})")
            if self.name_filter.lower() in (d.name or "").lower():
                self.address = d.address
                print(f"Target acquired: {d.name} [{d.address}]")
                return d
        print("No matching device found.")
        return None

    async def connect(self):
        """Connects to the device."""
        if not self.address:
            found = await self.scan()
            if not found:
                raise Exception("No PowerUp device found.")
        
        print(f"Connecting to {self.address}...")
        self.client = BleakClient(self.address)
        await self.client.connect()
        print(f"Connected to {self.address}")

    async def discover_services(self):
        """Prints all services and characteristics to help identify UUIDs."""
        if not self.client or not self.client.is_connected:
            print("Not connected.")
            return
        
        print("\n--- Services and Characteristics ---")
        self.candidate_uuids = []
        
        for service in self.client.services:
            print(f"[Service] {service.uuid} ({service.description})")
            for char in service.characteristics:
                props = ", ".join(char.properties)
                print(f"  [Char] {char.uuid} ({char.description}) - Props: {props}")
                
                # Collect candidate characteristics (vendor specific)
                if ("write" in char.properties or "write-without-response" in char.properties) and not char.uuid.startswith("0000"):
                     self.candidate_uuids.append(char.uuid)
                     
        print("------------------------------------\n")
        print("Candidate Control Characteristics (Vendor Specific):")
        for i, uuid in enumerate(self.candidate_uuids):
            print(f"{i}: {uuid}")
        print("")

    def _create_motor_command(self, throttle_percent, turn_percent=0):
        """
        Creates the byte command to send to the plane based on selected format.
        """
        # Safety clamp
        throttle_percent = max(0, min(100, throttle_percent))
        
        # Map 0-100 to 0-255
        val = int(throttle_percent * 2.55)
        
        if self.command_format == "2bytes":
            # [Left, Right]
            return bytearray([val, val])
        elif self.command_format == "4bytes":
            # Maybe [0, Left, 0, Right] or similar?
            # Let's try [Left, Left, Right, Right] or some padding
            # Just a guess: [Header, Left, Right, Checksum] ? 
            # Let's try just repeating
            return bytearray([val, val, val, val])
        elif self.command_format == "1byte":
            return bytearray([val])
        else:
            return bytearray([val, val])

    async def activate_all_devices_100(self):
        """
        Activates motors to 100%. 
        Ramps up to avoid brownout/protection trigger.
        """
        if not self.client or not self.client.is_connected:
            print("Not connected. Connecting...")
            await self.connect()

        print(f"Activating all devices to 100% using UUID {self.write_uuid} and format {self.command_format}...")
        
        # Ramp up
        steps = 10
        for i in range(1, steps + 1):
            throttle = int((i / steps) * 100)
            command = self._create_motor_command(throttle)
            
            try:
                await self.client.write_gatt_char(self.write_uuid, command)
                print(f"Set throttle: {throttle}%")
            except Exception as e:
                print(f"Failed to write to characteristic: {e}")
                return

            await asyncio.sleep(0.1) # Short delay between steps
            
        print("Full power reached!")

    async def stop(self):
        """Stops the motors."""
        if self.client and self.client.is_connected:
            print("Stopping...")
            try:
                await self.client.write_gatt_char(self.write_uuid, self._create_motor_command(0))
            except:
                pass

    async def disconnect(self):
        if self.client:
            await self.client.disconnect()
            print("Disconnected")

async def main():
    plane = PowerUpPlane()
    
    try:
        await plane.connect()
        await plane.discover_services()
        
        while True:
            if not plane.candidate_uuids:
                print("No suitable vendor specific characteristics found to control.")
                break
                
            print("\n--- Interactive Control ---")
            print(f"Current Write UUID: {plane.write_uuid}")
            print(f"Current Command Format: {plane.command_format}")
            print("Options:")
            print("  [index]: Select UUID from candidate list (0, 1, 2...)")
            print("  'f1': Set format to 1 byte")
            print("  'f2': Set format to 2 bytes (default)")
            print("  'f4': Set format to 4 bytes")
            print("  'fly': Test motors (ramp up, run 3s, stop)")
            print("  'q': Quit")
            
            cmd = input("Select option: ").strip().lower()
            
            if cmd == 'q':
                break
            elif cmd == 'fly':
                await plane.activate_all_devices_100()
                print("Running for 3 seconds...")
                await asyncio.sleep(3)
                await plane.stop()
            elif cmd == 'f1':
                plane.command_format = "1byte"
                print("Format set to 1 byte.")
            elif cmd == 'f2':
                plane.command_format = "2bytes"
                print("Format set to 2 bytes.")
            elif cmd == 'f4':
                plane.command_format = "4bytes"
                print("Format set to 4 bytes.")
            elif cmd.isdigit():
                idx = int(cmd)
                if 0 <= idx < len(plane.candidate_uuids):
                    plane.write_uuid = plane.candidate_uuids[idx]
                    print(f"Selected UUID: {plane.write_uuid}")
                else:
                    print("Invalid index.")
            else:
                print("Unknown command.")
        
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        await plane.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
