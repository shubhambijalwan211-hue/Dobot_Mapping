import os
import cv2
import csv
import numpy as np
import pandas as pd
import pydobot
import atexit
from flask import Flask, render_template, Response, request, jsonify

app = Flask(__name__)

# --- DOBOT CONFIGURATION ---
DOBOT_PORT = '/dev/ttyUSB0' # Ensure this is correct for your OS
device = None

print(f"Attempting to connect to Dobot on {DOBOT_PORT}...")
try:
    device = pydobot.Dobot(port=DOBOT_PORT, verbose=False)
    print("Dobot Connected successfully!")
except Exception as e:
    print(f"Warning: Could not connect to Dobot. Running in simulation mode. Error: {e}")

def cleanup_robot():
    if device is not None:
        device.close()
        print("Disconnected from Dobot.")
atexit.register(cleanup_robot)

# --- Global State ---
ROBOT_POSITIONS_FILE = 'dobot_recorded_positions.csv'
CALIBRATION_OUTPUT_FILE = 'calibration_data.csv'

try:
    df = pd.read_csv(ROBOT_POSITIONS_FILE)
    expected_robot_pts = df[['X', 'Y', 'Z']].head(9).values.tolist()
except Exception as e:
    print(f"Error reading CSV: {e}")
    expected_robot_pts = []

pixel_points = []   
robot_points = []   
homography_matrix = None

MIN_REACH = 100.0  
MAX_REACH = 320.0  
SAFE_Z_HEIGHT = 50.0 

def is_within_workspace(x, y):
    radius = np.sqrt(x**2 + y**2)
    return MIN_REACH <= radius <= MAX_REACH

def generate_frames():
    camera = cv2.VideoCapture(0) 
    while True:
        success, frame = camera.read()
        if not success:
            break
        else:
            ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/calibrate', methods=['POST'])
def calibrate():
    global pixel_points, robot_points, homography_matrix
    
    data = request.json
    u, v = data['u'], data['v']
    
    if len(pixel_points) < 9:
        current_index = len(pixel_points)
        robot_xyz = expected_robot_pts[current_index]
        
        pixel_points.append([u, v])
        robot_points.append([robot_xyz[0], robot_xyz[1]]) 
        
        file_exists = os.path.isfile(CALIBRATION_OUTPUT_FILE)
        with open(CALIBRATION_OUTPUT_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(['Pixel_U', 'Pixel_V', 'Robot_X', 'Robot_Y', 'Robot_Z'])
            writer.writerow([u, v, robot_xyz[0], robot_xyz[1], robot_xyz[2]])
            
        points_left = 9 - len(pixel_points)
        
        if points_left == 0:
            src_pts = np.array(pixel_points, dtype=np.float32).reshape(-1, 1, 2)
            dst_pts = np.array(robot_points, dtype=np.float32).reshape(-1, 1, 2)
            
            # Find Perspective Transformation
            homography_matrix, status = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
            
            # --- EVALUATE CALIBRATION ACCURACY (R2 SCORE) ---
            # Use the matrix to predict physical points from our pixel clicks
            predicted_pts = cv2.perspectiveTransform(src_pts, homography_matrix)
            
            actual_x = dst_pts[:, 0, 0]
            actual_y = dst_pts[:, 0, 1]
            pred_x = predicted_pts[:, 0, 0]
            pred_y = predicted_pts[:, 0, 1]
            
            # Calculate R2 for X
            ss_res_x = np.sum((actual_x - pred_x)**2)
            ss_tot_x = np.sum((actual_x - np.mean(actual_x))**2)
            r2_x = 1 - (ss_res_x / ss_tot_x) if ss_tot_x != 0 else 0
            
            # Calculate R2 for Y
            ss_res_y = np.sum((actual_y - pred_y)**2)
            ss_tot_y = np.sum((actual_y - np.mean(actual_y))**2)
            r2_y = 1 - (ss_res_y / ss_tot_y) if ss_tot_y != 0 else 0

            print("\n" + "="*30)
            print("=== CALIBRATION COMPLETE ===")
            print("="*30)
            print(f"R2 Score (X-axis): {r2_x:.4f} " + ("✅ Good" if r2_x > 0.95 else "❌ Bad"))
            print(f"R2 Score (Y-axis): {r2_y:.4f} " + ("✅ Good" if r2_y > 0.95 else "❌ Bad"))
            print("Matrix:\n", homography_matrix)
            print("="*30 + "\n")

            return jsonify({"status": f"Calibration Done! R2 X:{r2_x:.2f}, Y:{r2_y:.2f}", "points_left": 0})
            
        return jsonify({"status": f"Point recorded. Next target: {expected_robot_pts[current_index+1]}", "points_left": points_left})
    
    return jsonify({"status": "Already calibrated.", "points_left": 0})

@app.route('/reset_calibration', methods=['POST'])
def reset_calibration():
    global pixel_points, robot_points, homography_matrix
    pixel_points = []
    robot_points = []
    homography_matrix = None
    if os.path.exists(CALIBRATION_OUTPUT_FILE):
         os.remove(CALIBRATION_OUTPUT_FILE)
    return jsonify({"status": "Calibration reset. 9 points required."})

@app.route('/move', methods=['POST'])
def move_robot():
    if homography_matrix is None:
        return jsonify({"error": "System not calibrated!"}), 400
        
    data = request.json
    u, v = data['u'], data['v']
    
    pixel_vector = np.array([u, v, 1]).reshape(3, 1)
    physical_vector = np.dot(homography_matrix, pixel_vector)
    
    target_X = physical_vector[0][0] / physical_vector[2][0]
    target_Y = physical_vector[1][0] / physical_vector[2][0]
    
    if not is_within_workspace(target_X, target_Y):
        return jsonify({"error": f"Target ({target_X:.1f}, {target_Y:.1f}) is OUT OF BOUNDS!"}), 403

    if device:
        try:
            print(f"Moving Dobot to X: {target_X:.2f}, Y: {target_Y:.2f}")
            device.move_to(x=target_X, y=target_Y, z=SAFE_Z_HEIGHT, r=0, wait=False)
        except Exception as e:
            return jsonify({"error": f"Robot hardware error: {str(e)}"}), 500
    else:
        print(f"[SIMULATION] Moving to X: {target_X:.2f}, Y: {target_Y:.2f}")

    return jsonify({
        "status": "Moved Successfully", 
        "target": {"X": round(target_X, 2), "Y": round(target_Y, 2)}
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000, threaded=True)