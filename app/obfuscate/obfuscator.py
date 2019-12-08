import cv2

class Obfuscator:
    def __init__(self, kernel_size):
        self.kernel_size = (kernel_size, kernel_size)

    def obfuscate(self, image, boxes):
        for box in boxes:
            cutout = image[box.y_min:box.y_max, box.x_min:box.x_max]
            blured = cv2.GaussianBlur(cutout, self.kernel_size, cv2.BORDER_DEFAULT)
            image[box.y_min:box.y_max, box.x_min:box.x_max] = blured
        return image
