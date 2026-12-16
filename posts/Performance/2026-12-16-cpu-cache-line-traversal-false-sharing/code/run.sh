#!/usr/bin/env bash
# 컴파일 결과는 probe_classes/ 에 둔다 (저장소가 추적하지 않는다).
set -eu

CLASS_DIR=probe_classes
mkdir -p "$CLASS_DIR"
# javac 1.8 은 플랫폼 인코딩(한국어 윈도에서 MS949)으로 소스를 읽는다. 명시한다.
# 배열 배치를 읽으려고 sun.misc.Unsafe 를 쓴다. 내부 API 경고는 -XDignore.symbol.file 로 끈다
javac -encoding UTF-8 -XDignore.symbol.file -d "$CLASS_DIR" CacheLine.java

java -version 2>&1
echo
echo "PROCESSOR_IDENTIFIER=${PROCESSOR_IDENTIFIER:-unknown}"
# 물리 코어 수와 논리 프로세서 수를 같이 본다. 둘의 관계로 코어 구성을 짐작한다
powershell -NoProfile -Command "Get-CimInstance Win32_Processor | Format-List Name,NumberOfCores,NumberOfLogicalProcessors,L2CacheSize,L3CacheSize"
# @Contended 가 필드를 몇 바이트로 띄우는지 이 JVM 의 기본값을 본다
java -XX:+PrintFlagsFinal -version 2>/dev/null | grep -E "ContendedPaddingWidth|RestrictContended"
echo
# 64MB 배열 두 개를 쓰므로 힙을 넉넉히 준다
java -Xmx1g -Dfile.encoding=UTF-8 -cp "$CLASS_DIR" CacheLine
