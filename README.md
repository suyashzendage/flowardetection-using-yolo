# flowardetection-using-yolo

A lightweight Flask web app to detect and classify flowers into 5 categories using YOLOv8.

✨ Features

Trained YOLOv8 model (5 flower classes)

Flask UI for image upload & results display

SQLite for storing detection results

Pillow/NumPy preprocessing

⚙️ Setup
pip install ultralytics flask pillow numpy tensorflow
python app.py

Open http://127.0.0.1:5000/ in your browser.

🧠 Workflow

User registers or logs in via the Flask app

Upload image through the authenticated session

YOLOv8 detects flowers & classifies into 5 categories

Results saved in SQLite along with user reference

🚀 Training

Collect Images: Gather flower images for each of the 5 categories.

Convert to YOLO Format: Label images using a tool like LabelImg or Roboflow and export in YOLO format (class x_center y_center width height, normalized to [0,1]).

Organize Dataset: Place images and labels into train/, val/, and optional test/ directories.

Train the Model:
yolo detect train data=data.yaml model=yolov8n.pt epochs=10
