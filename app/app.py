"""
Copyright 2018 understand.ai
Modified 2019 Tomas3 Novak & Jakub Bures


Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

   http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
"""

import argparse
import json
import cv2
from pathlib import Path

from anonymize.anonymize import Anonymizer
from detect.detector import Detector
from encrypt.encrypter import Encrypter
from obfuscate.obfuscator import Obfuscator
from detect.weights import download_weights, get_weights_path

config = {
    'input_file': '',
    'output_path': '.',
    'video_format': 'inherit',
    'detector_thresholds': None,
    'detectors': None,
    'weights_path': 'anonymize/weights',
    'show_video': False
}


def parse_args():
    parser = argparse.ArgumentParser(
        description='AVRAAC: Automotive Video Recording Anonymizer with Asymmetric Cryptography.')
    parser.add_argument('--input', required=True,
                        metavar='/path/to/input/video/file',
                        help='Path to a video file that should be anonymized. '
                             'Supported video formats:[TODO].')
    parser.add_argument('--video-output', required=True,
                        metavar='/path/to/output/video/file',
                        help='Path to the file the anonymized video and detected boxes should be written to. '
                             'Video format can ve selected using --video-format')
    parser.add_argument('--pub-key-file', required=True,
                        metavar='/path/to/rsa/public/key/file',
                        help='Path to the RSA public key file.')
    parser.add_argument('--video-format', required=False,
                        metavar='avi/mp4/mkv/inherit',
                        help='Video format of output file. Supported video formats are avi/mp4/mkv. '
                             'Can be inherited from source file.', default='inherit')
    parser.add_argument('--face-threshold', type=float, required=False, default=0.3,
                        metavar='0.3',
                        help='Detection confidence needed to anonymize a detected face. '
                             'Must be in [0.001, 1.0]')
    parser.add_argument('--plate-threshold', type=float, required=False, default=0.3,
                        metavar='0.3',
                        help='Detection confidence needed to anonymize a detected license plate. '
                             'Must be in [0.001, 1.0]')
    parser.add_argument("-s", "--show-video", action="store_true",
                        help="Show video during the process.")
    args = parser.parse_args()

    print(f'input: {args.input}')
    print(f'video-output: {args.video_output}')
    print(f'video-format: {args.video_format}')
    print(f'face-threshold: {args.face_threshold}')
    print(f'plate-threshold: {args.plate_threshold}')
    print()

    return args


def initialize():
    args = parse_args()
    config["input_file"] = Path(args.input)
    if not config["input_file"].is_file():
        raise Exception(f"Input file '{args.input}' is not a file...")

    config["output_path"] = Path(args.video_output)
    config["output_path"].mkdir(exist_ok=True)
    if not config["output_path"].is_dir():
        raise Exception(f"Video output '{args.video_output}' is not a directory...")

    if args.video_format == 'inherit':
        config["video_format"] = config["input_file"].suffix
    else:
        config["video_format"] = args.video_format

    if args.face_threshold < 0.001 or args.face_threshold > 1.0:
        raise Exception(f"The face threshold must be in [0.001, 1.0]...")

    if args.plate_threshold < 0.001 or args.plate_threshold > 1.0:
        raise Exception(f"The plate threshold must be in [0.001, 1.0]...")

    config["weights_path"] = "anonymize/weights"

    download_weights(download_directory=config["weights_path"])

    config["detectors"] = {
        'face': Detector(kind='face', weights_path=get_weights_path(config["weights_path"], kind='face')),
        'plate': Detector(kind='plate', weights_path=get_weights_path(config["weights_path"], kind='plate'))
    }
    config["detector_thresholds"] = {
        'face': args.face_threshold,
        'plate': args.plate_threshold
    }

    config["show_video"] = args.show_video

    config["encrypter"] = Encrypter(args.pub_key_file)

    config["obfuscator"] = Obfuscator(25)

    return config


def save_detections(detections, detections_path):
    json_output = []
    for box in detections:
        json_output.append({
            'y_min': box.y_min,
            'x_min': box.x_min,
            'y_max': box.y_max,
            'x_max': box.x_max,
            'score': box.score,
            'kind': box.kind
        })
    with open(detections_path, 'w') as output_file:
        json.dump(json_output, output_file, indent=2)


def save_encryp_boxes(enc_box_list, enc_box_path):
    with open(enc_box_path, 'wb') as enc_box_file:
        for enc_box in enc_box_list:
            enc_box_file.write(enc_box)


def main():
    config = initialize()

    metadata_output_path = config["output_path"] / "metadata"
    metadata_output_path.mkdir(exist_ok=True)
    if not metadata_output_path.is_dir():
        raise Exception(f"Failed to create metadata output directory '{metadata_output_path}'.")

    encryp_pub_key_filename = metadata_output_path / "enc_public_pey.pem"
    with open(encryp_pub_key_filename, 'wb') as enc_pub_key_file:
        enc_pub_key_file.write(config["encrypter"].aes_key_rsa_encrypted)

    anonymizer = Anonymizer(obfuscator=config["obfuscator"], detectors=config["detectors"], encrypter=config["encrypter"])
    video_metadata, video_anonymized = anonymizer.anonymize_video(video_file=config["input_file"],
                                                                    video_format=config["video_format"],
                                                                    detection_thresholds=config["detector_thresholds"],
                                                                    show_video=config["show_video"])

    output_video_file = config["output_path"] / f"anonymized_{config['input_file'].name}"

    height, width, layers = video_anonymized[0].shape
    video_writer = cv2.VideoWriter(str(output_video_file), cv2.VideoWriter_fourcc(*'DIVX'), 10, (width, height))

    for frame_num, (metadata, frame) in enumerate(zip(video_metadata, video_anonymized)):
        detections = metadata[0]
        enc_box_list = metadata[1]

        save_detections(detections=detections,
                        detections_path=str(metadata_output_path / f"frame_{frame_num}.json"))

        save_encryp_boxes(enc_box_list=enc_box_list,
                          enc_box_path=str(metadata_output_path / f"frame_{frame_num}_encrypted.ebd"))

        video_writer.write(frame)

    video_writer.release()


if __name__ == '__main__':
    main()
