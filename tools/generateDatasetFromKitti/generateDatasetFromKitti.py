from pathlib import Path
import argparse, glob, random, shutil

def parse_args():
    parser = argparse.ArgumentParser(
        description='Randomly selects given number of images and stores them in a folder from folders downloaded using raw_data_downloader (http://www.cvlibs.net/download.php?file=raw_data_downloader.zip).')
    parser.add_argument('--in_folder', required=True,
                        metavar='/path/to/input/folder',
                        help='Path to a folder where raw_data_downloader downloaded all data.')
    parser.add_argument('--out_folder', required=True,
                        metavar='/path/to/output/folder',
                        help='Path where selected images shall be stored. ')
    parser.add_argument('--number_train', required=True, type=int,
                        metavar='/num/of/pictures/required',
                        help='Number of pictures that shall be selected to train dataset. ')
    parser.add_argument('--number_test', required=True, type=int,
                        metavar='/num/of/pictures/required',
                        help='Number of pictures that shall be selected to test dataset. ')
    parser.add_argument("--rgb", action="store_true",
                        help="Use 3 channel pictures (color). Otherwise B&W will be used.")
    args = parser.parse_args()

    print(f'Input folder: {args.in_folder}')
    print(f'Output folder: {args.out_folder}')
    print(f'Number of train images: {args.number_train}')
    print(f'Number of test images: {args.number_test}')
    print(f'RGB: {args.rgb}')
    print()

    return args


def extract_images(in_path, out_path, n_train, n_test, use_rgb):
    im_0, im_1 = (0, 1) if not use_rgb else (2, 3)

    file_list = glob.glob(str(in_path) + f'/*/*/image_0[{im_0}-{im_1}]/data/*.png')
    random.shuffle(file_list)

    if(len(file_list) < (n_train + n_test)):
        print(f"Warning: Requested number of files {n_train + n_test} is higher than number of available files."
              f" Extracting all ({len(file_list)}) available files.")
    else:
        train_file_list = file_list[:n_train]
        test_file_list = file_list[n_train:(n_train+n_test)]

    for file in train_file_list:
        name1 = Path(file).parent.parent.parent.name
        name2 = Path(file).parent.parent.name
        name3 = Path(file).name
        shutil.copyfile(file, str(out_path) + f"\\train\\{name1+'__'+name2+'__'+name3}")

    for file in test_file_list:
        name1 = Path(file).parent.parent.parent.name
        name2 = Path(file).parent.parent.name
        name3 = Path(file).name
        shutil.copyfile(file, str(out_path) + f"\\test\\{name1+'__'+name2+'__'+name3}")

    print(f"Extracting files successful")


if __name__ == '__main__':
    args = parse_args()

    in_path = Path(args.in_folder)
    if not in_path.is_dir():
        raise Exception(f"Given folder '{args.in_folder}'' does not exist.")

    out_path = Path(args.out_folder)
    try:
        out_path.mkdir(parents=True, exist_ok=True)
    except Exception:
        print(f"Failed to create output directory {out_path}")

    number_train = args.number_train
    number_test = args.number_test
    use_rgb = args.rgb

    if number_test > 0:
        test_dir = out_path.joinpath("test")
        try:
            test_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            print(f"Failed to create test directory {test_dir}")

    if number_train > 0:
        train_dir = out_path.joinpath("train")
        try:
            train_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            print(f"Failed to create train directory {train_dir}")

    extract_images(in_path, out_path, number_train, number_test, use_rgb)