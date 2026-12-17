"""COCO 어노테이션의 상자·RLE·키포인트 규칙을 표준 라이브러리만으로 재현한다.

규칙의 근거는 cocoapi 의 maskApi.c 와 mask.py 이다. 같은 규칙을 다시 구현해
손으로 센 값과 맞는지 확인하는 것이 목적이며, pycocotools 와 직접 대조한 것은 아니다.
"""

import json

HEIGHT, WIDTH = 4, 6

# 행 기준으로 적은 이진 마스크. 1 이 대상 픽셀이다.
MASK = [
    [0, 1, 1, 0, 0, 0],
    [0, 1, 1, 1, 0, 0],
    [0, 0, 1, 1, 0, 0],
    [0, 0, 0, 0, 0, 1],
]


def column_major(mask):
    """RLE 는 열 우선(Fortran order)으로 훑는다."""
    return [mask[r][c] for c in range(len(mask[0])) for r in range(len(mask))]


def rle_encode(flat):
    """첫 값은 항상 0 의 개수다. 첫 픽셀이 1 이면 0 이 들어간다."""
    counts, prev, run = [], 0, 0
    for value in flat:
        if value != prev:
            counts.append(run)
            run, prev = 0, value
        run += 1
    counts.append(run)
    return counts


def rle_decode(counts, size):
    flat, value = [], 0
    for run in counts:
        flat.extend([value] * run)
        value ^= 1
    height, width = size
    return [[flat[c * height + r] for c in range(width)] for r in range(height)]


def rle_area(counts):
    return sum(counts[1::2])


def counts_to_string(counts):
    """LEB128 과 비슷하지만 한 글자에 5비트를 싣고 아스키 48부터 쓴다."""
    out = []
    for i, value in enumerate(counts):
        x = value - counts[i - 2] if i > 2 else value
        more = True
        while more:
            c = x & 0x1F
            x >>= 5
            more = (x != -1) if (c & 0x10) else (x != 0)
            if more:
                c |= 0x20
            out.append(chr(c + 48))
    return "".join(out)


def string_to_counts(text):
    counts, pos = [], 0
    while pos < len(text):
        x, shift, more = 0, 0, True
        while more:
            c = ord(text[pos]) - 48
            x |= (c & 0x1F) << (5 * shift)
            more = bool(c & 0x20)
            pos += 1
            shift += 1
            if not more and (c & 0x10):
                x |= -1 << (5 * shift)
        if len(counts) > 2:
            x += counts[-2]
        counts.append(x)
    return counts


def bbox_of(mask):
    """[x, y, w, h], 0부터 센 좌표. 다각형·마스크 모두 이 형식으로 요약된다."""
    rows = [r for r, line in enumerate(mask) if any(line)]
    cols = [c for c in range(len(mask[0])) if any(line[c] for line in mask)]
    return [min(cols), min(rows), max(cols) - min(cols) + 1, max(rows) - min(rows) + 1]


def bbox_iou(dt, gt, crowd=False):
    """군집(crowd) 정답이면 합집합 자리에 예측 상자 넓이만 쓴다."""
    x1, y1 = max(dt[0], gt[0]), max(dt[1], gt[1])
    x2 = min(dt[0] + dt[2], gt[0] + gt[2])
    y2 = min(dt[1] + dt[3], gt[1] + gt[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    da, ga = dt[2] * dt[3], gt[2] * gt[3]
    union = da if crowd else da + ga - inter
    return inter / union


def keypoint_summary(keypoints):
    """[x, y, v] 세 값씩 반복한다. v: 0 라벨 없음, 1 가려짐, 2 보임."""
    triples = [keypoints[i:i + 3] for i in range(0, len(keypoints), 3)]
    return {
        "points": len(triples),
        "num_keypoints": sum(1 for _, _, v in triples if v > 0),
        "visibility": {v: sum(1 for t in triples if t[2] == v) for v in (0, 1, 2)},
    }


def show(mask):
    for line in mask:
        print("  " + " ".join(str(v) for v in line))


if __name__ == "__main__":
    print("== 마스크 (4행 x 6열) ==")
    show(MASK)

    flat = column_major(MASK)
    counts = rle_encode(flat)
    print("\n== RLE ==")
    print("열 우선 펼침 :", "".join(map(str, flat)))
    print("counts       :", counts, "합계", sum(counts), "= 4*6")
    print("넓이(홀수번째 합):", rle_area(counts), "/ 픽셀 직접 세기:", sum(map(sum, MASK)))

    text = counts_to_string(counts)
    print("압축 문자열  :", repr(text))
    print("복원 counts  :", string_to_counts(text))
    print("복원 마스크 일치:", rle_decode(string_to_counts(text), (HEIGHT, WIDTH)) == MASK)

    print("\n== 첫 픽셀이 1인 경우 ==")
    print("[1,1,1,1,1,1,0] ->", rle_encode([1, 1, 1, 1, 1, 1, 0]))

    print("\n== 상자 ==")
    box = bbox_of(MASK)
    print("bbox [x,y,w,h] :", box, " 상자 넓이", box[2] * box[3])

    print("\n== 군집 정답의 IoU ==")
    gt, dt = [0, 0, 8, 4], [2, 1, 2, 2]
    print("일반 IoU :", round(bbox_iou(dt, gt), 4))
    print("군집 IoU :", round(bbox_iou(dt, gt, crowd=True), 4))

    print("\n== 키포인트 (점 5개로 줄인 예) ==")
    kp = [10, 20, 2, 12, 18, 1, 0, 0, 0, 14, 22, 2, 9, 30, 2]
    print(keypoint_summary(kp))

    print("\n== 어노테이션 한 건 (JSON) ==")
    annotation = {
        "id": 1, "image_id": 7, "category_id": 1, "iscrowd": 1,
        "segmentation": {"size": [HEIGHT, WIDTH], "counts": counts},
        "area": rle_area(counts), "bbox": box,
    }
    print(json.dumps(annotation, ensure_ascii=False))
