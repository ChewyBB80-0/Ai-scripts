"""The last step of the shader look, on every finished frame in a folder: glow round bright things, contrast, darker corners.

    python town/look/grade.py <folder of jpgs>
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np


@lru_cache(maxsize=4)
def corners(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return (1 - 0.22*np.clip(((x/w - .5)/.62)**2 + ((y/h - .5)/.72)**2 - 0.35, 0, 1))[..., None]


def grade(im, glow=0.4):
    f = im.astype(np.float32)/255
    h, w = f.shape[:2]
    hot = f*np.clip((f.max(2, keepdims=True) - 0.8)/0.2, 0, 1)
    small = cv2.resize(hot, (w//4, h//4), interpolation=cv2.INTER_AREA)
    halo = cv2.resize(sum(cv2.GaussianBlur(small, (0, 0), q*w/1080) for q in (4, 12, 30))/3, (w, h))
    f = np.clip(1 - (1 - f)*(1 - np.clip(halo*glow, 0, 1)), 0, 1)
    f = f + 0.14*(f*f*(3 - 2*f) - f)
    f = np.clip(f, 0, 1)**(1/1.2)                     # phones are held in bright rooms
    grey = f.mean(2, keepdims=True)
    return (np.clip((grey + (f - grey)*1.05)*corners(h, w), 0, 1)*255).astype(np.uint8)


def one(path):
    cv2.imwrite(str(path), grade(cv2.imread(str(path))), [cv2.IMWRITE_JPEG_QUALITY, 95])


if __name__ == "__main__":
    cv2.setNumThreads(1)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, sorted(Path(sys.argv[1]).glob("*.jpg"))))
