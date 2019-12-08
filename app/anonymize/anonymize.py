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
    def __init__(self, detectors, obfuscator, encrypter):
        self.detectors = detectors
        self.obfuscator = obfuscator
        self.encrypter = encrypter

    def cut_boxes_from_frame(self, boxes, frame):
        cutouts = []
        for box in boxes:
            cutout = frame[box.y_min:box.y_max, box.x_min:box.x_max]
            cutouts.append(cutout)

        return cutouts

    def anonymize_image(self, image, detection_thresholds):
        assert set(self.detectors.keys()) == set(detection_thresholds.keys()),\
            'Detector names must match detection threshold names'
        frame_metadata = []
        anonymized_frames = []
        detected_boxes = []
        for kind, detector in self.detectors.items():
            # Detect faces and frames
            detected_boxes.extend(detector.detect(image, detection_threshold=detection_thresholds[kind]))

        # Cut faces and plates
        cutouts = self.cut_boxes_from_frame(detected_boxes, image)
        # Encrypt it
        encrypted_cutouts = [self.encrypter.encrypt_image(cutout) for cutout in cutouts]
        # Blur original vide
        blurred_frame = self.blur_boxes(detected_boxes, image)

        frame_metadata.append([new_boxes encrypted_cutouts])
        anonymized_frames.append(blurred_frame)
        # return self.obfuscator.obfuscate(image, detected_boxes), detected_boxes
        return frame_metadata, anonymized_frames

    def anonymize_video(self, video_file, video_format, detection_thresholds, show_video):
        print(f'Anonymizing video {video_file}...')
        video_metadata = []
        video_anonymized = []

        vid_stream = cv2.VideoCapture(str(video_file))
        if not vid_stream.isOpened():
            print("Error opening video stream or file")

        # Read until video is completed
        while vid_stream.isOpened():
            # Capture frame-by-frame
            ret, frame = vid_stream.read()
            np_frame = np.array(frame)
            if ret:
                print(f"Processing frame {(len(video_anonymized)+1)}...")
                metadata, anonymized_frame = self.anonymize_image(image=np_frame, detection_thresholds=detection_thresholds)

                video_metadata.append(metadata)
                video_anonymized.append(anonymized_frame)

                if show_video:
                    # Display the resulting frame
                    cv2.imshow('Frame', anonymized_frame)
                    cv2.waitKey(1)
            # Break the loop
            else:
                break

        # When everything done, release the video capture object
        vid_stream.release()

        # Closes all the frames
        cv2.destroyAllWindows()

        return video_metadata, video_anonymized
        # output_detections_path = output_file_path.with_suffix('.json')
        #
        # # Anonymize image
        # image = load_np_image(str(input_file_path))
        # #anonymized_image, detections = self.anonymize_image(image=image, detection_thresholds=detection_thresholds)
        # detections = self.anonymize_image(image=image, detection_thresholds=detection_thresholds)
        # #save_np_image(image=anonymized_image, image_path=str(output_image_path))
        # save_detections(detections=detections, detections_path=str(output_detections_path))
