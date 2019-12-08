import cv2
import glob

filename_list = [filename for filename in glob.glob('input/*.png')]
filename_list.sort()

height, width, layers = cv2.imread(filename_list[0]).shape
size = (width, height)

out = cv2.VideoWriter('project.avi', cv2.VideoWriter_fourcc(*'DIVX'), 10, size)

for filename in filename_list:
    img = cv2.imread(filename)
    out.write(img)
out.release()