import java.util.concurrent.CountDownLatch;
import java.util.concurrent.atomic.AtomicLongArray;

/**
 * 캐시 라인 단위로 메모리가 오간다는 것을 세 가지 실험으로 잰다.
 *
 * [1] 간격(stride) 실험 — 배열을 s 칸마다 건드린다. 건드리는 원소 수는 1/s 로 줄지만
 *     한 줄(64바이트 = int 16개) 안에서는 같은 줄을 읽으므로 시간이 거의 줄지 않는다
 * [2] 2차원 배열 순회 — 행 우선과 열 우선. 같은 원소를 같은 횟수로 더한다
 * [3] 거짓 공유 — 두 스레드가 서로 다른 칸을 증가시키되, 두 칸 사이 거리를 바꾼다
 *
 * 시간은 여러 번 재서 가장 짧은 값을 쓴다. 첫 회차는 JIT 컴파일 전이라 버린다.
 */
public class CacheLine {

    private static final int STRIDE_ARRAY_LENGTH = 16 * 1024 * 1024; // int 16M = 64MB
    private static final int MATRIX_SIZE = 4096;                      // 4096 x 4096 int = 64MB
    private static final long INCREMENTS_PER_THREAD = 20_000_000L;
    private static final int ROUNDS = 5;
    private static final int FALSE_SHARING_ROUNDS = 9;

    public static void main(String[] args) throws InterruptedException {
        printEnvironment();
        strideExperiment();
        matrixExperiment();
        falseSharingExperiment();
    }

    private static void printEnvironment() {
        System.out.println("== 환경 ==");
        System.out.println("java.version      " + System.getProperty("java.version"));
        System.out.println("java.vm.name      " + System.getProperty("java.vm.name"));
        System.out.println("os.arch           " + System.getProperty("os.arch"));
        System.out.println("processors        " + Runtime.getRuntime().availableProcessors());
        System.out.println("max heap (MB)     " + Runtime.getRuntime().maxMemory() / (1024 * 1024));
        printArrayLayout();
        System.out.println();
    }

    /** 배열 첫 원소가 객체 시작에서 몇 바이트 뒤에 오는지 — 칸 사이 거리를 바이트로 읽는 근거다. */
    private static void printArrayLayout() {
        try {
            java.lang.reflect.Field field = sun.misc.Unsafe.class.getDeclaredField("theUnsafe");
            field.setAccessible(true);
            sun.misc.Unsafe unsafe = (sun.misc.Unsafe) field.get(null);
            System.out.println("int[]  base/scale " + unsafe.arrayBaseOffset(int[].class)
                    + " / " + unsafe.arrayIndexScale(int[].class));
            System.out.println("long[] base/scale " + unsafe.arrayBaseOffset(long[].class)
                    + " / " + unsafe.arrayIndexScale(long[].class));
        } catch (ReflectiveOperationException e) {
            System.out.println("배열 배치를 읽지 못했다: " + e);
        }
    }

    // ---- [1] 간격 실험 ------------------------------------------------------

    private static long touchWithStride(int[] values, int stride) {
        long started = System.nanoTime();
        for (int i = 0; i < values.length; i += stride) {
            values[i] *= 3;
        }
        return System.nanoTime() - started;
    }

    private static void strideExperiment() {
        int[] values = new int[STRIDE_ARRAY_LENGTH];
        int[] strides = {1, 2, 4, 8, 16, 32, 64, 128, 256};
        System.out.println("== [1] 간격 실험 — int " + values.length + "개(64MB)를 s 칸마다 건드린다 ==");
        System.out.printf("%8s %12s %14s %12s%n", "stride", "touched", "best ms", "ns/touch");
        for (int stride : strides) {
            touchWithStride(values, stride); // JIT 데우기
            long best = Long.MAX_VALUE;
            for (int r = 0; r < ROUNDS; r++) {
                best = Math.min(best, touchWithStride(values, stride));
            }
            int touched = (values.length + stride - 1) / stride;
            System.out.printf("%8d %12d %14.2f %12.3f%n",
                    stride, touched, best / 1e6, (double) best / touched);
        }
        System.out.println();
    }

    // ---- [2] 2차원 배열 순회 ------------------------------------------------

    private static long sumRowMajor(int[][] matrix) {
        long sum = 0;
        for (int i = 0; i < matrix.length; i++) {
            for (int j = 0; j < matrix[i].length; j++) {
                sum += matrix[i][j];
            }
        }
        return sum;
    }

    private static long sumColumnMajor(int[][] matrix) {
        long sum = 0;
        for (int j = 0; j < matrix[0].length; j++) {
            for (int i = 0; i < matrix.length; i++) {
                sum += matrix[i][j];
            }
        }
        return sum;
    }

    private static void matrixExperiment() {
        int[][] matrix = new int[MATRIX_SIZE][MATRIX_SIZE];
        for (int i = 0; i < MATRIX_SIZE; i++) {
            for (int j = 0; j < MATRIX_SIZE; j++) {
                matrix[i][j] = (i * 31 + j) & 7;
            }
        }
        System.out.println("== [2] " + MATRIX_SIZE + " x " + MATRIX_SIZE + " int 배열 합계 ==");
        long rowBest = Long.MAX_VALUE;
        long columnBest = Long.MAX_VALUE;
        long rowSum = 0;
        long columnSum = 0;
        for (int r = 0; r <= ROUNDS; r++) {
            long started = System.nanoTime();
            rowSum = sumRowMajor(matrix);
            long rowElapsed = System.nanoTime() - started;
            started = System.nanoTime();
            columnSum = sumColumnMajor(matrix);
            long columnElapsed = System.nanoTime() - started;
            if (r > 0) { // 0회차는 JIT 데우기
                rowBest = Math.min(rowBest, rowElapsed);
                columnBest = Math.min(columnBest, columnElapsed);
            }
        }
        System.out.printf("행 우선 (i 바깥, j 안쪽)  %8.1f ms  합계 %d%n", rowBest / 1e6, rowSum);
        System.out.printf("열 우선 (j 바깥, i 안쪽)  %8.1f ms  합계 %d%n", columnBest / 1e6, columnSum);
        System.out.printf("열 우선 / 행 우선          %8.1f 배%n", (double) columnBest / rowBest);
        System.out.println();
    }

    // ---- [3] 거짓 공유 -------------------------------------------------------

    /**
     * 스레드 수만큼 칸을 distance 간격으로 두고, 각 스레드가 자기 칸만 증가시킨다.
     * 돌려주는 값: [0] 전체 시간, [1..] 스레드별로 출발 신호부터 자기 루프가 끝날 때까지의 시간.
     * 스레드별 시간을 따로 보는 이유는, 두 스레드 중 하나만 느린 경우와 둘 다 느린 경우를
     * 가르기 위해서다. 거짓 공유는 둘 다를 느리게 만든다.
     */
    private static long[] runIncrementers(int threadCount, int distance) throws InterruptedException {
        final AtomicLongArray counters = new AtomicLongArray(distance * threadCount + 1);
        final long[] finishedAt = new long[threadCount];
        final CountDownLatch ready = new CountDownLatch(threadCount);
        final CountDownLatch start = new CountDownLatch(1);
        Thread[] workers = new Thread[threadCount];
        for (int t = 0; t < threadCount; t++) {
            final int slot = t * distance;
            final int index = t;
            workers[t] = new Thread(() -> {
                ready.countDown();
                try {
                    start.await();
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    return;
                }
                for (long n = 0; n < INCREMENTS_PER_THREAD; n++) {
                    counters.incrementAndGet(slot);
                }
                finishedAt[index] = System.nanoTime(); // 루프가 끝난 뒤 한 번만 쓴다
            });
            workers[t].start();
        }
        ready.await();
        long started = System.nanoTime();
        start.countDown();
        for (Thread worker : workers) {
            worker.join();
        }
        long[] result = new long[threadCount + 1];
        result[0] = System.nanoTime() - started;
        for (int t = 0; t < threadCount; t++) {
            if (counters.get(t * distance) != INCREMENTS_PER_THREAD) {
                throw new IllegalStateException("카운터 값이 틀렸다");
            }
            result[t + 1] = finishedAt[t] - started;
        }
        return result;
    }

    private static void reportConfiguration(String label, int threadCount, int distance,
                                            long baseline) throws InterruptedException {
        runIncrementers(threadCount, distance); // JIT 데우기
        long[][] rounds = new long[FALSE_SHARING_ROUNDS][];
        for (int r = 0; r < FALSE_SHARING_ROUNDS; r++) {
            rounds[r] = runIncrementers(threadCount, distance);
        }
        java.util.Arrays.sort(rounds, (a, b) -> Long.compare(a[0], b[0]));
        StringBuilder threads = new StringBuilder();
        for (int t = 1; t <= threadCount; t++) {
            threads.append(String.format("%7.1f", rounds[0][t] / 1e6));
        }
        System.out.printf("%-26s %8.1f %8.1f %8.1f %8.2f   %s%n", label,
                rounds[0][0] / 1e6,
                rounds[FALSE_SHARING_ROUNDS / 2][0] / 1e6,
                rounds[FALSE_SHARING_ROUNDS - 1][0] / 1e6,
                baseline > 0 ? (double) rounds[0][0] / baseline : 1.0,
                threads);
        if (threadCount > 1) {
            // 회차마다 두 스레드가 각각 걸린 시간. 빠른 회차부터 적는다
            StringBuilder perRound = new StringBuilder("    회차별 스레드 ms:");
            for (long[] round : rounds) {
                perRound.append(String.format(" %.0f/%.0f", round[1] / 1e6, round[2] / 1e6));
            }
            System.out.println(perRound);
        }
    }

    private static void falseSharingExperiment() throws InterruptedException {
        System.out.println("== [3] 거짓 공유 — 스레드마다 자기 칸을 "
                + INCREMENTS_PER_THREAD + "번 incrementAndGet, " + FALSE_SHARING_ROUNDS + "회 ==");
        System.out.printf("%-26s %8s %8s %8s %8s   %s%n",
                "구성", "최소ms", "중앙ms", "최대ms", "최소/1T", "최소 회차의 스레드별 ms");
        runIncrementers(1, 1); // JIT 데우기
        long single = Long.MAX_VALUE;
        for (int r = 0; r < FALSE_SHARING_ROUNDS; r++) {
            single = Math.min(single, runIncrementers(1, 1)[0]);
        }
        reportConfiguration("1 스레드", 1, 1, single);
        // 64(512B)·512(4KB)는 대조군이다. 캐시 라인 공유만이 원인이라면 16 이상은 모두 1스레드와 비슷해야 한다
        int[] distances = {1, 2, 4, 8, 16, 64, 512};
        for (int distance : distances) {
            String label = "2 스레드, 거리 " + distance + " (" + distance * 8 + "B)";
            reportConfiguration(label, 2, distance, single);
        }
        System.out.println();
    }
}
