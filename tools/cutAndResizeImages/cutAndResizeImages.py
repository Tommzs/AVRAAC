from pathlib import Path
import argparse, glob, cv2


def parse_args():
    parser = argparse.ArgumentParser(
        description='Resize all images to given resolution. If change of the ratio different, thus cut is necessary, it centers the cut.')
    parser.add_argument('--in_folder', required=True,
                        metavar='/path/to/input/folder',
                        help='Path to a folder where images are.')
    parser.add_argument('--x_res', required=True, type=int,
                        help='X part of required resolution. ')
    parser.add_argument('--y_res', required=True, type=int,
                        help='Y part of required resolution. ')
    args = parser.parse_args()

    print(f'Input folder: {args.in_folder}')
    print(f'Required resolution: {args.x_res}x{args.y_res}')
    print()

    return args


def resize_images(in_path, target_x, target_y):
    ratio = target_x / target_y
    for file in glob.glob(str(in_path) + '/*'):
        try:
            im = cv2.imread(file)
            im_y, im_x, _ = im.shape

            cut1_y = int(im_x / ratio)
            cut2_x = int(im_y * ratio)

            cut1_ok = False if cut1_y > im_y else True
            cut2_ok = False if cut2_x > im_x else True

            selected_cut = 0
            if cut1_ok and cut2_ok:
                if (cut1_y * im_x) > (cut2_x * im_x):
                    selected_cut = 1
                else:
                    selected_cut = 2
            elif cut1_ok:
                selected_cut = 1
            elif cut2_ok:
                selected_cut = 2
            else:
                raise Exception("None of the pre-cuts were ok. This shall never happen.")

            start_x, end_x, start_y, end_y = (0, im_x, 0, im_y)

            if selected_cut == 1:
                if im_y > cut1_y:
                    start_y = int((im_y - cut1_y) / 2)
                    end_y = im_y - start_y
            elif selected_cut == 2:
                if im_x > cut2_x:
                    start_x = int((im_x - cut2_x) / 2)
                    end_x = im_x - start_x

            im = cv2.resize(im[start_y:end_y, start_x:end_x, :], (target_x, target_y), interpolation=cv2.INTER_AREA)
            cv2.imwrite(file, im)
        except:
            print(f'File {file} could not be read as image.')

    print(f"Extracting files successful")


if __name__ == '__main__':
    args = parse_args()

    in_path = Path(args.in_folder)
    if not in_path.is_dir():
        raise Exception(f"Given folder '{args.in_folder}'' does not exist.")

    resize_images(in_path, args.x_res, args.y_res)
