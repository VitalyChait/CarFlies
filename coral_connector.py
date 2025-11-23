import os
import time
import paramiko
import socket

class CoralBoard:
    """
    A class to manage connection to a Coral Dev Board Mini via SSH.
    """
    def __init__(self, ip_address='192.168.100.2', username='mendel', key_filename=None, password=None):
        """
        Initialize the CoralBoard connector.
        
        :param ip_address: IP address of the board (default: 192.168.100.2 for USB gadget mode)
        :param username: SSH username (default: mendel)
        :param key_filename: Path to private key file (default: tries ~/.config/mdt/keys/mdt.key)
        :param password: Password for password-based auth (default: None)
        """
        self.ip_address = ip_address
        self.username = username
        self.password = password
        self.client = None
        
        # Try to locate MDT key if not provided and no password provided
        if not key_filename and not password:
            mdt_key_path = os.path.expanduser('~/.config/mdt/keys/mdt.key')
            if os.path.exists(mdt_key_path):
                self.key_filename = mdt_key_path
            else:
                self.key_filename = None
                print("Warning: No SSH key found and no password provided. Connection may fail if keys are required.")
        else:
            self.key_filename = key_filename

    def connect(self, timeout=10):
        """
        Establish SSH connection to the board.
        """
        print(f"Connecting to {self.username}@{self.ip_address}...")
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        try:
            connect_args = {
                'hostname': self.ip_address,
                'username': self.username,
                'timeout': timeout,
                'look_for_keys': False # We explicitly handle keys
            }
            
            if self.key_filename:
                print(f"Using private key: {self.key_filename}")
                connect_args['key_filename'] = self.key_filename
            
            if self.password:
                connect_args['password'] = self.password

            # If we have neither, paramiko might try agent or default keys if we allowed it, 
            # but let's try password 'mendel' as a fallback if nothing else is set?
            # Actually, let's stick to what was passed.
            
            self.client.connect(**connect_args)
            print("Successfully connected!")
            return True
            
        except paramiko.AuthenticationException:
            print("Authentication failed. Check credentials or keys.")
            return False
        except paramiko.SSHException as e:
            print(f"SSH connection error: {e}")
            return False
        except socket.timeout:
            print(f"Connection timed out connecting to {self.ip_address}.")
            return False
        except Exception as e:
            print(f"Error connecting: {e}")
            return False

    def execute_command(self, command):
        """
        Execute a command on the board and return stdout, stderr.
        """
        if not self.client:
            print("Not connected.")
            return None, None

        print(f"Executing: {command}")
        stdin, stdout, stderr = self.client.exec_command(command)
        
        # Read output
        out = stdout.read().decode('utf-8').strip()
        err = stderr.read().decode('utf-8').strip()
        
        if out:
            print(f"[STDOUT]\n{out}")
        if err:
            print(f"[STDERR]\n{err}")
            
        return out, err

    def upload_file(self, local_path, remote_path):
        """
        Upload a file to the board via SFTP.
        """
        if not self.client:
            print("Not connected.")
            return False

        try:
            sftp = self.client.open_sftp()
            print(f"Uploading {local_path} to {remote_path}...")
            sftp.put(local_path, remote_path)
            sftp.close()
            print("Upload successful.")
            return True
        except Exception as e:
            print(f"Failed to upload file: {e}")
            return False

    def close(self):
        if self.client:
            self.client.close()
            print("Connection closed.")

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

if __name__ == "__main__":
    # Simple test if run directly
    # Try default connection
    board = CoralBoard()
    if board.connect():
        board.execute_command('cat /etc/os-release')
        board.close()

