from coral_connector import CoralBoard
import os

def main():
    # Define paths
    local_script = "powerup_driver.py"
    remote_script = "/home/mendel/powerup_driver.py"
    
    if not os.path.exists(local_script):
        print(f"Error: {local_script} not found locally.")
        return

    print("--- Deploying PowerUp 4.0 Driver to Coral Board ---")
    
    with CoralBoard() as board:
        # 1. Upload the driver
        if board.upload_file(local_script, remote_script):
            
            # 2. Install dependencies on the board
            print("Installing 'bleak' on the board (requires internet)...")
            # Check if bleak is installed?
            out, _ = board.execute_command("pip3 show bleak")
            if not out:
                print("Installing bleak...")
                out, err = board.execute_command("pip3 install bleak")
                if err and ("Could not find a version" in err or "Network is unreachable" in err):
                    print("Warning: Failed to install bleak. Ensure board has internet (Wi-Fi or shared via USB).")
            else:
                print("bleak is already installed.")

            # 3. Run the driver (optional, or just tell user)
            print("\nDeployment complete!")
            print(f"You can now run the driver on the board via SSH:")
            print(f"  python3 {remote_script}")
            
        else:
            print("Deployment failed.")

if __name__ == "__main__":
    main()

