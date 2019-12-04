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
from pathlib import Path

from anonymize.anonymize import Anonymizer
from detect.detector import Detector
from detect.weights import  download_weights, get_weights_path


def parse_args():
    parser = argparse.ArgumentParser(
        description='AVRAAC: Automotive Video Recording Anonymizer with Asymmetric Cryptography.')
    parser.add_argument('--input', required=True,
                        metavar='/path/to/input/video/file',
                        help='Path to a video file that should be anonymized. '
                             'Supported video formats:[TODO].')
    parser.add_argument('--video-output', required=True,
                        metavar='/path/to/output/video/file',
                        help='Path to the file the anonymized video should be written to. '
                             'Video format can ve selected using --video-format')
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
    args = parser.parse_args()

    print(f'input: {args.input}')
    print(f'video-output: {args.video_output}')
    print(f'video-format: {args.video_format}')
    print(f'face-threshold: {args.face_threshold}')
    print(f'plate-threshold: {args.plate_threshold}')
    print()

    return args


def main(input_file_path, output_file_path, video_format,
         face_threshold, plate_threshold):

    weights_path_static = "anonymize/weights"
    download_weights(download_directory=weights_path_static)

    detectors = {
        'face': Detector(kind='face', weights_path=get_weights_path(weights_path_static, kind='face')),
        'plate': Detector(kind='plate', weights_path=get_weights_path(weights_path_static, kind='plate'))
    }
    detection_thresholds = {
        'face': face_threshold,
        'plate': plate_threshold
    }
    anonymizer = Anonymizer(obfuscator=None, detectors=detectors)
    anonymizer.anonymize_video(input_file_path=Path(input_file_path), output_file_path=Path(output_file_path),
                                detection_thresholds=detection_thresholds, video_format=video_format)


if __name__ == '__main__':
    args = parse_args()
    main(input_file_path=args.input, output_file_path=args.video_output,
         video_format=args.video_format,
         face_threshold=args.face_threshold, plate_threshold=args.plate_threshold)
