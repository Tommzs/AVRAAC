import cv2, glob, argparse
from pathlib import Path
from google_drive_downloader import GoogleDriveDownloader as gdd
import numpy as np
import tensorflow as tf

parser = argparse.ArgumentParser(
    description='Detects faces and licence plates in all images in folder and saves it as yolo annotation.')
parser.add_argument('--folder', required=True,
                    metavar='/path/to/input/folder',
                    help='Path to a folder where images are.')
parser.add_argument('--plate_threshold',
                    help='Threshold for licence plates (0-1). ',
                    default=0.5)
parser.add_argument('--face_threshold',
                    help='Threshold for faces (0-1). ',
                    default=0.5)

args = parser.parse_args()

dataset_path = Path(args.folder)
file_extensions = [".png", ".jpg"]
plate_threshold = float(args.plate_threshold)
face_threshold = float(args.face_threshold)

weights_path = Path(str(dataset_path) + "\\weights")

WEIGHTS_GDRIVE_IDS = {
    '1.0.0': {
        'face': '1B65O_Wuj5oGyhRf9XPw9buPEGkWvfSh-',
        'plate': '1lhW9l0kqHHHBurRNhX0whE4YjJ85VVa8'
    }
}

def get_weights_path(base_path, kind, version='1.0.0'):
    assert version in WEIGHTS_GDRIVE_IDS.keys(), f'Invalid weights version "{version}"'
    assert kind in WEIGHTS_GDRIVE_IDS[version].keys(), f'Invalid weights kind "{kind}"'

    return str(Path(base_path) / f'weights_{kind}_v{version}.pb')


def _download_single_model_weights(download_directory, kind, version):
    file_id = WEIGHTS_GDRIVE_IDS[version][kind]
    weights_path = get_weights_path(base_path=download_directory, kind=kind, version=version)
    if Path(weights_path).exists():
        return

    print(f'Downloading {kind} weights to {weights_path}')
    gdd.download_file_from_google_drive(file_id=file_id, dest_path=weights_path, unzip=False)


def download_weights(download_directory, version='1.0.0'):
    for kind in ['face', 'plate']:
        _download_single_model_weights(download_directory=download_directory, kind=kind, version=version)

download_weights(weights_path)

class Box:
    def __init__(self, x_min, y_min, x_max, y_max, score, kind):
        self.x_min = float(x_min)
        self.y_min = float(y_min)
        self.x_max = float(x_max)
        self.y_max = float(y_max)
        self.score = float(score)
        self.kind = str(kind)

    def __repr__(self):
        return f'Box({self.x_min}, {self.y_min}, {self.x_max}, {self.y_max}, {self.score}, {self.kind})'

    def __eq__(self, other):
        if isinstance(other, Box):
            return (self.x_min == other.x_min and self.y_min == other.y_min and
                    self.x_max == other.x_max and self.y_max == other.y_max and
                    self.score == other.score and self.kind == other.kind)
        return False

class Detector:
    def __init__(self, kind, weights_path):
        self.kind = kind

        self.detection_graph = tf.Graph()
        with self.detection_graph.as_default():
            od_graph_def = tf.GraphDef()
            with tf.gfile.GFile(weights_path, 'rb') as fid:
                serialized_graph = fid.read()
                od_graph_def.ParseFromString(serialized_graph)
                tf.import_graph_def(od_graph_def, name='')

        conf = tf.ConfigProto()
        conf.gpu_options.allow_growth = True
        self.session = tf.Session(graph=self.detection_graph, config=conf)

    def _convert_boxes(self, num_boxes, scores, boxes, image_height, image_width, detection_threshold):
        assert detection_threshold >= 0.001, 'Threshold can not be too close to "0".'

        result_boxes = []
        for i in range(int(num_boxes)):
            score = float(scores[i])
            if score < detection_threshold:
                continue

            y_min, x_min, y_max, x_max = map(float, boxes[i].tolist())
            box = Box(y_min=y_min, x_min=x_min,
                      y_max=y_max, x_max=x_max,
                      score=score, kind=self.kind)
            result_boxes.append(box)
        return result_boxes

    def detect(self, image, detection_threshold):
        image_tensor = self.detection_graph.get_tensor_by_name('image_tensor:0')
        num_detections = self.detection_graph.get_tensor_by_name('num_detections:0')
        detection_scores = self.detection_graph.get_tensor_by_name('detection_scores:0')
        detection_boxes = self.detection_graph.get_tensor_by_name('detection_boxes:0')

        image_height, image_width, channels = image.shape
        assert channels == 3, f'Invalid number of channels: {channels}. ' \
                              f'Only images with three color channels are supported.'

        np_images = np.array([image])
        num_boxes, scores, boxes = self.session.run(
            [num_detections, detection_scores, detection_boxes],
            feed_dict={image_tensor: np_images})

        converted_boxes = self._convert_boxes(num_boxes=num_boxes[0], scores=scores[0], boxes=boxes[0],
                                              image_height=image_height, image_width=image_width,
                                              detection_threshold=detection_threshold)
        return converted_boxes


def create_yolo_annotation(file, classes, boxes):
    box_file = open(file, "w")
    for box in boxes:
        width = (box.x_max - box.x_min)
        height = (box.y_max - box.y_min)
        x = box.x_min + (width / 2)
        y = box.y_min + (height / 2)
        box_file.write(f"{classes[box.kind]} {x} {y} {width} {height}\n")
    box_file.close()


face_detector = Detector(kind='face', weights_path=get_weights_path(weights_path, kind='face'))
plate_detector = Detector(kind='plate', weights_path=get_weights_path(weights_path, kind='plate'))

classes = {"face": 0, "plate": 1}
classes_file = open(str(dataset_path) + "\\classes.txt", "w")
for key in classes:
    classes_file.write(key + "\n")
classes_file.close()

for file in glob.glob(str(dataset_path) + "\\*"):
    if Path(file).suffix in file_extensions:
        print(f"Processing file {file}")
        image = cv2.imread(file)

        detected_boxes = []
        detected_boxes.extend(face_detector.detect(image, detection_threshold=face_threshold))
        detected_boxes.extend(plate_detector.detect(image, detection_threshold=plate_threshold))

        create_yolo_annotation(Path(file).with_suffix(".txt"), classes, detected_boxes)
