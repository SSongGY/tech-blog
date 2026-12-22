---
title: "COCO 어노테이션 형식 — 이미지 정답의 상자·마스크·키포인트를 저장하는 구조"
date: 2026-12-18
categories: [PE]
subcategory: ai
track: pe
tags: [정보관리기술사, 인공지능, 개념정리, coco, rle, 키포인트]
description: "COCO 어노테이션 JSON이 상자·다각형·RLE·키포인트를 한 항목에 담는 방식과, iscrowd 값이 분할 표현을 가르는 이유, RLE 압축 규칙과 군집 IoU를 직접 계산으로 확인해 정리했다."
difficulty: 중급
feature: coco-annotation-format
environment: ["Python 3.13.5", "COCO 공식 형식 문서 (cocodataset.github.io format-data.htm, 2026-12-18 열람)", "cocoapi maskApi.c·mask.py (master, 2026-12-18 열람)", "Lin et al., Microsoft COCO (arXiv 1405.0312)"]
verification: executed
verified: true
topic_id: pe-361
---

## 들어가며

이번 글에서는 이미지 학습용 정답 파일의 사실상 공통 형식인 COCO 어노테이션 JSON이 상자·마스크·키포인트(관절 같은 특징점)를 어떻게 저장하는지 다룬다.

다음 상황을 가정해 보자. 외주 업체가 만든 이미지 정답 파일을 받아 객체 탐지 모델을 학습시키는데 정확도가 오르지 않는다. 담당자는 학습률과 모델 크기를 바꿔 가며 며칠씩 다시 학습시킨다. 뒤늦게 정답을 이미지 위에 그려 보니 상자의 너비와 높이가 틀리고 마스크는 행과 열이 뒤바뀌어 있다. 상자를 `[x1,y1,x2,y2]`로 내보낸 도구의 값을 그대로 넣었고, 열 우선으로 읽어야 할 마스크를 행 우선으로 읽은 것이다. 시험에서는 상자·마스크·키포인트를 어떤 필드로 저장하는지, 왜 군집 객체만 RLE로 저장하는지를 묻는다.

> 1차 자료는 COCO 공식 형식 문서와 공식 API 소스(cocoapi)다. 표준화 기구의 규격은 아니며 데이터셋 운영 주체가 정한 사실상 표준이다.
> 예제는 같은 규칙을 표준 라이브러리로 다시 구현해 손 계산과 맞는지 확인한 것이고, pycocotools를 설치해 대조한 것은 아니다.

## 정의

COCO 어노테이션 형식은 **이미지·범주·대상별 정답(상자, 분할 영역, 키포인트)을 하나의 JSON 파일에 담는 데이터셋 기록 형식**이다.
공식 문서는 최상위 키를 `info`·`images`·`annotations`·`licenses` 4가지로 둔다고 적는다. 범주(`categories`)는 탐지에서 `id`·`name`·`supercategory`를 가진다.

## 등장 배경

이전에는 데이터셋마다 정답 파일 형식이 달라 도구와 평가 코드를 매번 새로 만들어야 했다. 또 대상의 위치를 상자 하나로만 적으면 서로 겹친 대상이나 가려진 대상의 정확한 영역을 알 수 없다.
COCO는 대상 하나마다 항목 하나를 두고, 같은 항목에 상자·분할 영역·키포인트를 함께 담는 방식으로 이를 풀었다. 사람 무리처럼 개별 분리가 어려운 대상은 따로 표시(`iscrowd`)해 평가에서 다르게 다룬다.

## 구성요소 5가지

공식 문서가 정한 어노테이션 항목의 필드는 다음과 같다.

| 번호 | 필드 | 내용 |
|---|---|---|
| ① | `id`·`image_id`·`category_id` | 항목 번호, 속한 이미지, 대상의 범주 |
| ② | `bbox` | `[x, y, width, height]`. 왼쪽 위 모서리 기준이고 0부터 센다 |
| ③ | `segmentation` | `iscrowd=0`이면 다각형 목록, `iscrowd=1`이면 RLE |
| ④ | `area`·`iscrowd` | 영역 넓이, 군집 여부(0 또는 1) |
| ⑤ | `keypoints`·`num_keypoints` | 키포인트 항목에만 추가되는 두 필드 |

- **다각형은 여러 개일 수 있다.** 한 객체가 가려져 조각나면 다각형이 여러 개 필요하다고 공식 문서가 밝힌다.
- **`keypoints`는 길이 3k 배열**이다. `[x1, y1, v1, ...]`처럼 점마다 세 값을 쓰고 k는 그 범주에 정의된 점의 수다.
- **가시성 `v`는 3가지 값**이다. `0`은 라벨 없음(이때 x=y=0), `1`은 라벨은 있으나 보이지 않음, `2`는 라벨이 있고 보임이다.
- **`num_keypoints`는 `v>0`인 점의 개수**다. 군집·작은 대상은 0이 될 수 있다.
- 범주 쪽에는 점 이름 배열 `keypoints`와, 점 사이 연결을 적은 `skeleton`(간선 쌍 목록, 시각화용)이 붙는다. 키포인트는 사람 범주에만 라벨링되어 있다.

## 도식

![COCO 어노테이션 JSON의 구조](fig/coco-annotation-structure.svg)

> **출처**: [COCO 공식 형식 문서 (format-data)](https://raw.githubusercontent.com/cocodataset/cocodataset.github.io/master/dataset/format-data.htm) — Object Detection·Keypoint Detection 절

## 동작 원리 — RLE 4가지 규칙

RLE(Run-Length Encoding, 같은 값이 이어지는 구간을 길이로 적는 압축)는 `{"size": [높이, 너비], "counts": [...]}`로 저장한다. 공식 소스(maskApi.c, mask.py)에서 확인한 규칙은 4가지다.

1. **열 우선으로 훑는다.** 마스크를 열 단위로 이어 붙여 한 줄로 만든다(mask.py의 Python 인코더가 Fortran order로 재배열한다). 행 우선으로 읽으면 마스크가 전치된다.
2. **`counts`의 첫 값은 항상 0의 개수**다. 첫 픽셀이 1이면 첫 값이 0이 된다.
3. **넓이는 홀수 번째(인덱스 1, 3, ...) 값의 합**이다. 그 자리가 1이 이어진 구간이다.
4. **문자열로 줄일 때는 앞앞 값과의 차를 쓴다.** 세 번째 값부터 `counts[i] - counts[i-2]`를 저장하고, 한 글자에 5비트와 이어짐 표시 1비트를 싣고 아스키 48을 더한다. 음수는 부호를 확장해 처리한다. 이 문자열 형태는 JSON의 `counts`가 문자열로 들어 있는 경우에 쓰인다.

군집 정답의 IoU(Intersection over Union, 예측과 정답이 겹친 넓이를 합집합 넓이로 나눈 값)는 평가에서 다르게 계산한다. mask.py는 이를 `area(교집합) / area(dt)`로 적는다(dt는 예측). 합집합 자리에 예측 영역 넓이만 쓰므로, 예측이 군집 영역 안에 있으면 1에 가깝다.

## 직접 계산

[전체 코드](code/coco_rle.py)는 4행 6열 마스크를 열 우선으로 펼쳐 RLE로 만들고, 압축 문자열로 바꿨다가 되돌린다. 실행 기록은 `code/output.txt`다.

```text
== 마스크 (4행 x 6열) ==
  0 1 1 0 0 0
  0 1 1 1 0 0
  0 0 1 1 0 0
  0 0 0 0 0 1

열 우선 펼침 : 000011001110011000000001
counts       : [4, 2, 2, 3, 2, 2, 8, 1] 합계 24 = 4*6
넓이(홀수번째 합): 8 / 픽셀 직접 세기: 8
압축 문자열  : '42210O6O'
복원 마스크 일치: True
[1,1,1,1,1,1,0] -> [0, 6, 1]
bbox [x,y,w,h] : [1, 0, 5, 4]  상자 넓이 20
일반 IoU : 0.125
군집 IoU : 1.0
```

압축 문자열은 손으로도 검산된다. counts 8개에서 세 번째 값부터 앞앞 값과의 차를 구하면 `4, 2, 2, 1, 0, -1, 6, -1`이고, 한 글자씩 아스키 48(`'0'`)을 더하면 `4 2 2 1 0` 뒤에 -1이 `O`, 6이 `6`, -1이 `O`가 된다. 마스크 픽셀은 8개인데 상자 넓이는 20이므로, 이 대상은 상자 안의 40%만 실제 대상이고 나머지 60%는 배경이다. 군집 IoU 예제에서는 정답 상자(8×4) 안에 예측 상자(2×2)가 들어 있어 일반 IoU는 0.125이지만 군집 IoU는 1.0이다.

## 비교

| 구분 | 경계 상자 | 다각형 | RLE 마스크 | 키포인트 |
|---|---|---|---|---|
| 저장값 | `[x,y,w,h]` | 꼭짓점 목록 | `counts` 배열 또는 문자열 | `[x,y,v]`×k |
| 맞는 과제 | 탐지 | 개별 대상 분할 | 군집·겹친 영역 분할 | 자세 추정 |
| 정밀도 | 낮음 | 윤곽을 따라감 | 픽셀 단위 | 점 단위 |
| 크기 | 숫자 4개 | 꼭짓점 수에 비례 | 영역 모양에 비례 | 점 수에 비례 |

## 적용 시 고려사항

1. **좌표 기준을 먼저 확인한다.** COCO 상자는 `[x,y,w,h]`, 0부터 센다. `[x1,y1,x2,y2]` 형식을 쓰는 도구의 결과를 그대로 넣으면 너비·높이가 틀린다.
2. **마스크 방향을 확인한다.** RLE는 열 우선이라 행 우선 배열을 그대로 인코딩하면 전치된 마스크가 저장된다.
3. **`iscrowd`가 분할 표현과 평가 방식을 함께 정한다.** 군집으로 표시하면 RLE로 저장하고 IoU 정의도 달라지므로, 일반 대상을 군집으로 잘못 표시하면 평가 점수가 달라진다.
4. **`area`와 `bbox`는 `segmentation`에서 만들어지는 값**이다. 분할을 고치고 둘을 갱신하지 않으면 한 항목 안에서 값이 서로 어긋난다.
5. **키포인트의 `v`를 지우지 않는다.** `v=0`의 좌표는 0이므로, 좌표만 보고 "이미지 왼쪽 위에 있다"고 읽으면 안 된다.

## 정리

COCO 항목은 **필드 5가지**(식별자, `bbox`, `segmentation`, `area`·`iscrowd`, 키포인트)로 기억한다. 암기 단서는 다음 3가지다.

- 상자는 **`[x,y,w,h]`, 0부터** 센다.
- RLE는 **열 우선, 첫 값은 0의 개수, 넓이는 홀수 번째 합**이다.
- 키포인트는 **`v`가 0·1·2**이고 `num_keypoints`는 `v>0`의 개수다.

> 기출 답안: [기출문제 — 이미지 데이터 어노테이션(정답 라벨 붙이기)의 유형과 기법](../../exam/2026-12-17-image-data-annotation-types/index.md)

## 참고 자료

- [COCO 공식 형식 문서 (format-data)](https://raw.githubusercontent.com/cocodataset/cocodataset.github.io/master/dataset/format-data.htm) — 2026-12-18 열람
- [cocoapi maskApi.c](https://github.com/cocodataset/cocoapi/blob/master/common/maskApi.c) — RLE 인코딩·문자열 압축·IoU
- [cocoapi mask.py](https://github.com/cocodataset/cocoapi/blob/master/PythonAPI/pycocotools/mask.py) — 입력 배열 방향, 상자 형식, 군집 IoU
- [Lin et al., Microsoft COCO: Common Objects in Context](https://arxiv.org/abs/1405.0312)
