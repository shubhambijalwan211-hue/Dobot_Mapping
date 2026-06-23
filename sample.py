# import pydobot
# from time import sleep

# # --- CONFIGURATION ---
# # Linux serial port for the Dobot Magician
# PORT = '/dev/ttyUSB0' 

# print(f"Connecting to Dobot on {PORT}...")
# try:
#     # Initialize connection to the robot
#     device = pydobot.Dobot(port=PORT, verbose=False)
#     print("Connected successfully!")
    
#     # --- MOVEMENT SEQUENCE ---
#     # The move_to function controls all 4 Degrees of Freedom: (x, y, z, r)
#     # wait=True ensures the program pauses until the movement is physically complete
    
#     # 1. Move to a safe "Home" or neutral position
#     print("Moving to neutral position...")
#     # device.move_to(x=250, y=0, z=50, r=0, wait=True)
#     # sleep(1)
#     device.move_to(x=241.55612182617188,y=85.95838928222656,z=-35.44287872314453, r=0, wait=True)

#     # # # 2. Test Y-axis (Left/Right)
#     # print("Testing Y-axis (Base Rotation)...")
#     # device.move_to(x=250, y=100, z=50, r=0, wait=True)   # Move Left
#     # device.move_to(x=250, y=-100, z=50, r=0, wait=True)  # Move Right
#     # device.move_to(x=250, y=0, z=50, r=0, wait=True)     # Center
    
#     # # 3. Test X-axis (Forward/Backward)
#     # print("Testing X-axis (Extension)...")
#     # device.move_to(x=300, y=0, z=50, r=0, wait=True)     # Reach forward
#     # device.move_to(x=200, y=0, z=50, r=0, wait=True)     # Pull back
#     # device.move_to(x=250, y=0, z=50, r=0, wait=True)     # Center

#     # # 4. Test Z-axis (Up/Down)
#     # print("Testing Z-axis (Elevation)...")
#     # device.move_to(x=250, y=0, z=100, r=0, wait=True)    # Move Up
#     # device.move_to(x=250, y=0, z=0, r=0, wait=True)      # Move Down
#     # device.move_to(x=250, y=0, z=50, r=0, wait=True)     # Center

#     # # 5. Test R-axis (End-effector Rotation)
#     # print("Testing R-axis (Tool Rotation)...")
#     # device.move_to(x=250, y=0, z=50, r=90, wait=True)    # Rotate 90 degrees clockwise
#     # device.move_to(x=250, y=0, z=50, r=-90, wait=True)   # Rotate 90 degrees counter-clockwise
#     # # device.move_to(x=250, y=0, z=50, r=0, wait=True)     # Reset rotation

#     print("All DOF tests complete!")

# except Exception as e:
#     print(f"An error occurred: {e}")

# finally:
#     # Always cleanly disconnect the port when the script finishes or fails
#     if 'device' in locals():
#         device.close()
#         print("Disconnected from Dobot.")





import pydobot
import csv
import time

# 1. Hardcode your port here based on what you found in Step 1
port = '/dev/ttyUSB0' 
print(f"Connecting to Dobot on port {port}...")

# 2. Define the CSV file name
csv_filename = "dobot_recorded_positions1.csv"

try:
    # Initialize the Dobot connection
    device = pydobot.Dobot(port=port, verbose=False)
    print("Successfully connected!\n")

    # 3. Open the CSV file in 'write' mode
    with open(csv_filename, mode='w', newline='') as file:
        writer = csv.writer(file)
        
        # Write the header row (Joint values removed)
        writer.writerow(['Timestamp', 'X', 'Y', 'Z', 'R'])
        
        print(f"--- Recording Started ---")
        print(f"Saving data to: {csv_filename}")
        print("1. Press the physical unlock button on the Dobot arm to move it manually.")
        print("2. Press [Enter] on your keyboard to record the current position.")
        print("3. Type 'q' and press [Enter] to quit and save the file.\n")
        
        # 4. Loop to wait for user input
        while True:
            user_input = input("Press [Enter] to save position (or 'q' to quit): ")
            
            if user_input.lower() == 'q':
                print("\nExiting and saving file...")
                break
            
            # Fetch the current pose from the robot
            # We still have to unpack the joints from the function, but we just won't save them
            (x, y, z, r, j1, j2, j3, j4) = device.pose()
            
            # Get the exact time the button was pressed
            current_time = time.strftime("%H:%M:%S")
            
            # Write only the XYZ and R data row to the CSV
            writer.writerow([current_time, x, y, z, r])
            
            # Give immediate feedback in the console
            print(f"   -> Saved: X={x:.1f}, Y={y:.1f}, Z={z:.1f}, R={r:.1f} at {current_time}")

except Exception as e:
    print(f"\nAn error occurred: {e}")
    print("Troubleshooting: If you got a 'Permission denied' error, run this in your terminal:")
    print(f"sudo chmod 666 {port}")

finally:
    # Always close the connection safely
    if 'device' in locals():
        device.close()
        print("Disconnected from Dobot.")