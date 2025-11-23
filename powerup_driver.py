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
        found_write = False
        for service in self.client.services:
            print(f"[Service] {service.uuid} ({service.description})")
            for char in service.characteristics:
                props = ", ".join(char.properties)
                print(f"  [Char] {char.uuid} ({char.description}) - Props: {props}")
                
                # Attempt to auto-detect a writeable characteristic if standard one is not found
                if "write" in char.properties or "write-without-response" in char.properties:
                    # Heuristic: usually the one for control
                    print(f"    -> Potential control characteristic!")
                    if not found_write:
                         self.write_uuid = char.uuid
                         # found_write = True # Don't lock it, just hint
        print("------------------------------------\n")
        print(f"Using Write UUID: {self.write_uuid}")

    def _create_motor_command(self, throttle_percent, turn_percent=0):
        """
        Creates the byte command to send to the plane.
        NOTE: This protocol is assumed based on previous versions. 
        PowerUp 4.0 might require specific byte sequences.
        
        PowerUp 3.0 Example:
        Byte 0: Throttle (0-255, but often scaled 0-200)
        """
        # Safety clamp
        throttle_percent = max(0, min(100, throttle_percent))
        
        # Protocol Hypothesis: 
        # Just sending a single byte for throttle might be enough for simple test.
        # Or it might need a structured packet.
        # 0-100 map to 0-200 (heuristic)
        val = int(throttle_percent * 2)
        
        return bytearray([val])

    async def activate_all_devices_100(self):
        """
        Activates motors to 100%. 
        Ramps up to avoid brownout/protection trigger.
        """
        if not self.client or not self.client.is_connected:
            print("Not connected. Connecting...")
            await self.connect()

        print("Activating all devices to 100%...")
        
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
                print("Check if the UUID is correct using discover_services()")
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
    # Default usage: Scan, Connect, Discover, Ramp Up
    plane = PowerUpPlane()
    
    try:
        await plane.connect()
        await plane.discover_services()
        
        cmd = input("Type 'fly' to activate 100% power, or 'q' to quit: ")
        if cmd.strip().lower() == 'fly':
            await plane.activate_all_devices_100()
            await asyncio.sleep(2) # Run for 2 seconds
            await plane.stop()
        
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        await plane.disconnect()

if __name__ == "__main__":
    asyncio.run(main())

