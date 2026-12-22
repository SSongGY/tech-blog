---
title: "기출문제 — 이미지 데이터 어노테이션(정답 라벨 붙이기)의 유형과 기법"
date: 2026-12-17
categories: [PE]
subcategory: exam
track: exam
exam_kind: short
tags: [정보관리기술사, 기출문제, data-annotation, computer-vision, coco]
description: "이미지 어노테이션을 학습용 정답 라벨을 붙이는 작업으로 정의하고, 분류·경계 상자·다각형·마스크·키포인트 5가지 유형과 수동·반자동 기법, 품질 관리 고려사항을 정리한 단답형 답안. 표준이 없어 2차 자료 4건을 교차 확인했다."
difficulty: 중급
environment: ["Lin et al., Microsoft COCO (arXiv 1405.0312v3, 2015-02-21)", "Kirillov et al., Segment Anything (arXiv 2304.02643, 2023-04)", "pycocotools (cocodataset/cocoapi, 2026-12-17 열람)", "CVAT 문서 (docs.cvat.ai, 2026-12-17 열람)"]
verification: manual-only
verified: true
---

기출문제는 이미지 데이터에 정답을 붙이는 어노테이션의 유형과 기법을 묻는다. 유형 이름만 나열하면
감점이다. **어떤 과제(탐지·분할·자세)에 어떤 표현을 쓰고, 표현이 정밀해질수록 비용이 어떻게 달라지는지**를
써야 한다.

> 1차 자료 없음. 2차 자료 4건을 교차 확인해 정리했다. (§10)
>
> **실행 검증 없음.** 이미지 어노테이션 유형을 규정한 표준은 찾지 못했다. 데이터셋 논문 두 편
> (COCO 2014 제출·2015 개정, Segment Anything 2023), 데이터셋 도구 코드(pycocotools), 어노테이션 도구 문서(CVAT)를
> 대조했다. 서로 다른 조직의 자료지만 어느 것도 어노테이션 유형을 규정한 공식 규격은 아니다.
> COCO 공식 사이트의 형식 설명은 읽히지 않아(스크립트 렌더링) 코드와 도구 문서로 대신 확인했다.

---

## Ⅰ. 정의

이미지 데이터 어노테이션(Data Annotation)은 **이미지 속 대상에 위치·영역·속성 같은 정답 정보를 붙여 지도학습용 학습 데이터로 만드는 작업**이다.
COCO 논문은 대상을 하나하나 영역으로 따서 표시한 인스턴스 단위 분할을 데이터셋의 특징으로 든다.

## Ⅱ. 유형과 기법

![이미지 어노테이션 유형 5가지](fig/annotation-types.svg)

> **출처**: [COCO 논문 (arXiv 1405.0312)](https://arxiv.org/abs/1405.0312) · [pycocotools 소스 mask.py·coco.py·cocoeval.py](https://github.com/cocodataset/cocoapi/tree/master/PythonAPI/pycocotools) · [CVAT, COCO 형식 문서](https://docs.cvat.ai/docs/dataset_management/formats/format-coco/) (2차 자료 기반)

### 가. 유형 5가지

| 유형 | 저장하는 값 | 맞는 과제 | 근거 |
|---|---|---|---|
| ① 분류 | 이미지 전체의 라벨 | 이미지 분류 | 일반적 정의 |
| ② 경계 상자 | `[x y w h]`, 0부터 센 좌표 | 객체 탐지 | pycocotools mask.py |
| ③ 다각형 | 윤곽을 따라간 꼭짓점 목록 | 인스턴스 분할 | CVAT COCO 문서(`is_crowd`가 아니면 다각형) |
| ④ 마스크 | 픽셀 영역, RLE로 압축 | 분할, 겹친 군집 | mask.py(RLE), CVAT(`is_crowd`면 RLE) |
| ⑤ 키포인트 | 점 좌표와 가시성 값, 점을 잇는 `skeleton` | 자세 추정 | coco.py·cocoeval.py |

- RLE(Run-Length Encoding)는 같은 값이 이어지는 구간을 길이로 적는 압축이며, 홀수 번째 값이 0의 개수다(mask.py).
- 키포인트 평가는 가시성 값이 0보다 큰 점만 쓰고, 사람 자세는 점 17개 기준의 상수를 쓴다(cocoeval.py).
- CVAT은 도형으로 직사각형(회전 가능)·다각형·폴리라인·점·타원·직육면체·스켈레톤·브러시를 제공한다(문서 내비게이션 기준).
  COCO 형식으로 내보낼 때는 상자·회전 상자·다각형·마스크·타원(마스크로 변환)이 지원된다.

### 나. 기법 3가지

① **수동 작업**: 작업자가 도구로 상자·다각형을 직접 그린다. 정확하지만 느리다.
② **모델 보조(반자동)**: 모델이 먼저 제안한 라벨을 사람이 고친다. Segment Anything은 이 방향으로
이미지 1,100만 장에 마스크 10억 개 규모의 데이터셋(SA-1B)을 만들었다고 밝힌다. 구체 절차는 논문 본문을 읽지 못해 쓰지 않는다.
③ **검수와 합의**: 한 이미지를 여럿이 표시하고 영역 겹침(IoU)으로 일치도를 재거나, 샘플을 뽑아 재검토한다.

## Ⅲ. 고려사항

1. **과제에 맞는 표현을 고른다.** 탐지에 마스크까지 칠하면 비용만 늘어난다
2. **라벨 정의서를 먼저 쓴다.** 가려진 대상, 경계가 불분명한 대상을 어떻게 표시할지가 일관성을 좌우한다
3. **형식을 표준 형식으로 내보낸다.** COCO 같은 널리 쓰는 형식은 학습·평가 도구가 이미 읽는다
4. **개인정보와 저작권을 점검한다.** 얼굴·번호판이 찍힌 이미지는 수집 근거와 비식별 조치를 확인한다

> 개념 정리: [COCO 어노테이션 형식 — 이미지 정답의 상자·마스크·키포인트를 저장하는 구조](../../ai/2026-12-18-coco-annotation-format-bbox-rle-keypoints/index.md)

끝

## 답안 작성 메모

- **먼저 쓸 것**: 정의 한 줄, 유형 5가지를 "분류 → 상자 → 다각형·마스크 → 키포인트" 화살표 한 줄로 그린 모식도.
- **점수가 갈리는 지점**: 유형마다 **어느 과제에 쓰는지** 짝지어 쓰는 것. 다각형과 마스크가 같은 분할의 다른 표현임을 한 줄 쓰면 차별이 된다.
- **시간이 모자라면**: 기법은 ①②만 쓰고 고려사항은 1·2번만 남긴다.
- **쓰지 않은 것**: 라벨링 비용·속도 수치, 도구별 점유율은 원 출처를 확인하지 못해 쓰지 않았다. Pascal VOC 형식은 공식 문서에 접속하지 못해 다루지 않았다.
- **개수 정리**: 유형 5, 기법 3, 고려사항 4.

## 참고 자료

- [T.-Y. Lin et al., Microsoft COCO: Common Objects in Context, arXiv 1405.0312v3 (2015-02-21 개정)](https://arxiv.org/abs/1405.0312) — 인스턴스 분할 라벨 데이터셋 (논문, 초록만 확인)
- [A. Kirillov et al., Segment Anything, arXiv 2304.02643 (2023-04)](https://arxiv.org/abs/2304.02643) — SA-1B 규모 (논문, 초록만 확인)
- [cocodataset/cocoapi, pycocotools](https://github.com/cocodataset/cocoapi/tree/master/PythonAPI/pycocotools) — 상자·RLE·키포인트 처리 코드 (2차, 2026-12-17 열람)
- [CVAT, COCO 형식 문서](https://docs.cvat.ai/docs/dataset_management/formats/format-coco/) — 도구가 지원하는 도형과 내보내기 범위 (2차, 2026-12-17 열람)
