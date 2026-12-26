"""scipy.ndimage 가운데 쓰는 것만 opencv 로"""
import cv2, numpy as np
def gaussian_filter(v, s, truncate=4): k = int(s * truncate + .5) * 2 + 1; return cv2.GaussianBlur(np.asarray(v, 'f8'), (k, k), s, borderType=cv2.BORDER_REFLECT)
def distance_transform_edt(m): return cv2.distanceTransform(m.astype('u1'), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
K = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], 'u1')
def binary_dilation(m, iterations=1): return cv2.dilate(m.astype('u1'), K, iterations=iterations) > 0
def binary_closing(m, iterations=1): return cv2.erode(cv2.dilate(m.astype('u1'), K, iterations=iterations), K, iterations=iterations) > 0
def uniform_filter(v, size): return cv2.blur(np.asarray(v, 'f8'), (size[1], size[0]))
