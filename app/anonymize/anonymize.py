import numpy as np
from PIL import Image
import cv2


def load_np_image(image_path):
    image = Image.open(image_path).convert('RGB')
    np_image = np.array(image)
    return np_image


def save_np_image(image, image_path):
    pil_image = Image.fromarray((image).astype(np.uint8), mode='RGB')
    pil_image.save(image_path)


class Anonymizer:
    def __init__(self, detectors, obfuscator):
        self.detectors = detectors
        self.obfuscator = obfuscator

    def anonymize_image(self, image, detection_thresholds):
        assert set(self.detectors.keys()) == set(detection_thresholds.keys()),\
            'Detector names must match detection threshold names'
        detected_boxes = []
        for kind, detector in self.detectors.items():
            new_boxes = detector.detect(image, detection_threshold=detection_thresholds[kind])
            detected_boxes.extend(new_boxes)
        # return self.obfuscator.obfuscate(image, detected_boxes), detected_boxes
        return detected_boxes

    def anonymize_video(self, video_file, video_format, detection_thresholds, show_video):
        print(f'Anonymizing video {video_file}...')
        video_detections = []
        video_out = []

        vid_stream = cv2.VideoCapture(str(video_file))
        if not vid_stream.isOpened():
            print("Error opening video stream or file")

        # Read until video is completed
        while vid_stream.isOpened():
            # Capture frame-by-frame
            ret, frame = vid_stream.read()
            if ret:
                print(f"Processing frame {(len(video_detections)+1)}...")
                detections = self.anonymize_image(image=frame, detection_thresholds=detection_thresholds)
                video_detections.append(detections)

                if show_video:
                    # Display the resulting frame
                    cv2.imshow('Frame', frame)
                    cv2.waitKey(1)
            # Break the loop
            else:
                break

        # When everything done, release the video capture object
        vid_stream.release()

        # Closes all the frames
        cv2.destroyAllWindows()

        return video_detections
        # output_detections_path = output_file_path.with_suffix('.json')
        #
        # # Anonymize image
        # image = load_np_image(str(input_file_path))
        # #anonymized_image, detections = self.anonymize_image(image=image, detection_thresholds=detection_thresholds)
        # detections = self.anonymize_image(image=image, detection_thresholds=detection_thresholds)
        # #save_np_image(image=anonymized_image, image_path=str(output_image_path))
        # save_detections(detections=detections, detections_path=str(output_detections_path))
