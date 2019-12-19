import cv2
import argparse
import json
import numpy as np

from Crypto.Hash import SHA
from Crypto.PublicKey import RSA
from Crypto.Cipher import AES, PKCS1_v1_5
from Crypto import Random
from pathlib import Path
from base64 import b64decode


class Box(object):
    def __init__(self, raw_box):
	    self.__dict__ = raw_box


def parse_args():
    parser = argparse.ArgumentParser(
        description='AVRAAC Decrypter: Decrypts videos encrypted by AVRAAC.')
    parser.add_argument('--input', required=True,
                        metavar='/path/to/encrypted/video/file',
                        help='Path to a video file that should be decrypted.')
    parser.add_argument('--output', required=True,
                        metavar='/path/where/decrypted/video/shall/be/saved',
                        help='Path to the folder the decrypted video shall be written to. ')
    parser.add_argument('--private-key-file', required=True,
                        metavar='/path/to/rsa/private/key/file',
                        help='Path to the RSA private key file.')
    parser.add_argument('--video-format', required=False,
                        metavar='avi/mp4/mkv/inherit',
                        help='Video format of output file. Supported video formats are avi/mp4/mkv. '
                             'Can be inherited from source file.', default='inherit')
    args = parser.parse_args()

    print(f'input: {args.input}')
    print(f'output: {args.output}')
    print(f'video-format: {args.video_format}')
    print(f'private-key: {args.private_key_file}')
    print()

    return args


def decrypt_frame(image, boxes, boxes_data, key):
    raw_enc_data = b64decode(boxes_data['ciphertext'])

    cipher = AES.new(key, AES.MODE_EAX, nonce=b64decode(boxes_data['nonce']))
    raw_data = cipher.decrypt(raw_enc_data)

    try:
        cipher.verify(b64decode(boxes_data['tag']))
        print("The message is authentic.")
    except ValueError:
        print("Key incorrect or message corrupted")

    prev_end = 0
    for box in boxes:
        x_len = box.x_max-box.x_min
        y_len = box.y_max-box.y_min
        data_len = x_len*y_len*3
        box_raw_data = raw_data[prev_end:(prev_end+data_len)]
        prev_end = prev_end+data_len
        box_data = np.frombuffer(box_raw_data, np.uint8)
        box_data = np.reshape(box_data, (y_len, x_len, 3))
        image[box.y_min:box.y_max, box.x_min:box.x_max] = box_data

    return image


def decrypt_video(vid_stream, meta_path, aes_key):
    video_decrypted = []
    # Read until video is completed
    while vid_stream.isOpened():
        # Capture frame-by-frame
        ret, frame = vid_stream.read()
        np_frame = np.array(frame)
        if ret:
            print(f"Processing frame {(len(video_decrypted) + 1)}...")

            boxes = []
            with open(meta_path / f"frame_{len(video_decrypted)}.json", "r") as box_data:
                raw_boxes = json.loads(box_data.read())
                for raw_box in raw_boxes:
                    boxes.append(Box(raw_box))

            with open(meta_path / f"frame_{len(video_decrypted)}_encrypted.ebd") as encrypted_boxes:
                boxes_data = json.loads(encrypted_boxes.read())

            decrypted_frame = decrypt_frame(image=np_frame, boxes=boxes, boxes_data=boxes_data, key=aes_key)
            video_decrypted.append(decrypted_frame)

        # Break the loop
        else:
            break

    # When everything done, release the video capture object
    vid_stream.release()
    return video_decrypted



def main():
    args = parse_args()

    out_path = Path(args.output)
    try:
        out_path.mkdir(parents=True, exist_ok=True)
    except Exception:
        print(f"Failed to create output directory {out_path}")

    vid_path = Path(args.input)
    if not vid_path.is_file():
        raise Exception(f"Given video file '{args.input}'' does not exist.")

    vid_stream = cv2.VideoCapture(str(vid_path))
    if not vid_stream.isOpened():
        raise Exception(f"Error opening video stream of '{args.input}'.")

    meta_path = vid_path.parent / "metadata"

    if not meta_path.is_dir():
        raise Exception(f"Missing metadata folder that shall be in the same folder as '{args.input}'.")

    rsa_key_path = Path(args.private_key_file)
    if not rsa_key_path.is_file():
        raise Exception(f"Given private key file '{args.private_key_file}'' does not exist.")
    rsa_key = RSA.importKey(open(rsa_key_path).read())
    cipher = PKCS1_v1_5.new(rsa_key)
    dsize = SHA.digest_size
    sentinel = Random.new().read(16 + dsize)

    aes_key_path = meta_path / "enc_public_key.pem"
    if not aes_key_path.is_file():
        raise Exception(f"Missing 'enc_public_key.pem' key file that"
                        f"shall be in metadata folder next to given video file.")

    with open(aes_key_path, 'rb') as aes_key_file:
        encrypted_aes_key = aes_key_file.read()

    message = cipher.decrypt(encrypted_aes_key, sentinel)

    digest = SHA.new(message[:-dsize]).digest()
    if not digest == message[-dsize:]:  # Note how we DO NOT look for the sentinel
        raise Exception(f"Decryption of AES public key not successful.")

    decrypted_aes_key = message[:-dsize]
    aes_key = decrypted_aes_key

    decrypted_video = decrypt_video(vid_stream, meta_path, aes_key)

    height, width, layers = decrypted_video[0].shape
    output_video_file = Path(args.output) / f"deanonymized_{vid_path.name}"
    video_writer = cv2.VideoWriter(str(output_video_file.absolute()), cv2.VideoWriter_fourcc(*'IYUV'), 10, (width, height))

    for frame in decrypted_video:
        video_writer.write(frame)
    video_writer.release()


if __name__ == '__main__':
    main()