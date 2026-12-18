import asyncio
import time
import hashlib
from dataclasses import dataclass

@dataclass
class Frame:
    seq: int
    timestamp: float
    phash: str
    changed: bool

class SharedState:
    def __init__(self):
        self.latest_frame: Frame | None = None
        self.intent: str = ""
        self.intent_epoch: int = 0
        self.state_event = asyncio.Event()
        self.action_queue: asyncio.Queue = asyncio.Queue()

state = SharedState()

# 1. OBSERVE: 30 FPS screen stream with single-slot overwrite (handles backpressure)
async def observe(duration_s: float = 5.0):
    seq = 0
    start = time.perf_counter()
    while time.perf_counter() - start < duration_s:
        seq += 1
        # Simulate frame diff / perceptual hash check (replace with mss + imagehash)
        changed = (seq % 10 == 0)
        phash = hashlib.md5(f"ui_state_{seq // 15}".encode()).hexdigest()[:8]
        state.latest_frame = Frame(seq=seq, timestamp=time.perf_counter(), phash=phash, changed=changed)
        if changed:
            state.state_event.set()  # Credit-saving gate: only wake infer() on change
        await asyncio.sleep(1 / 30)

# 2. LISTEN: Streaming STT intent updates with mid-sentence cancellation epoch
async def listen(duration_s: float = 5.0):
    script = [(0.8, "click search"), (1.9, "wait no click settings"), (3.2, "scroll down")]
    start = time.perf_counter()
    idx = 0
    while time.perf_counter() - start < duration_s and idx < len(script):
        await asyncio.sleep(0.05)
        if time.perf_counter() - start >= script[idx][0]:
            state.intent = script[idx][1]
            state.intent_epoch += 1
            state.state_event.set()
            idx += 1

# 3. INFER: Async streaming model call (cancels immediately if intent_epoch changes)
async def infer(duration_s: float = 5.0):
    start = time.perf_counter()
    while time.perf_counter() - start < duration_s:
        try:
            await asyncio.wait_for(state.state_event.wait(), timeout=0.2)
        except asyncio.TimeoutError:
            continue
        state.state_event.clear()

        if not state.latest_frame:
            continue
        snap_frame = state.latest_frame
        snap_epoch = state.intent_epoch

        # Simulate fast multimodal streaming (2 FPS = ~450ms total, first command ready faster)
        await asyncio.sleep(0.18)
        if state.intent_epoch != snap_epoch:
            # Mid-sentence override -> abort stale generation
            continue

        cmd = {
            "action": state.intent or "observe_noop",
            "frame_seq": snap_frame.seq,
            "phash": snap_frame.phash,
            "epoch": snap_epoch,
            "t_origin": snap_frame.timestamp,
        }
        await state.action_queue.put(cmd)

# 4. EXECUTE: Validate freshness (hash + epoch) before acting
async def execute(duration_s: float = 5.0, latencies: list = None):
    start = time.perf_counter()
    while time.perf_counter() - start < duration_s:
        try:
            cmd = await asyncio.wait_for(state.action_queue.get(), timeout=0.2)
        except asyncio.TimeoutError:
            continue

        cur = state.latest_frame
        if cmd["epoch"] != state.intent_epoch:
            continue  # Dropped: user changed instruction
        if cur and cur.phash != cmd["phash"]:
            continue  # Dropped: UI changed while model was thinking

        latency_ms = (time.perf_counter() - cmd["t_origin"]) * 1000
        if latencies is not None:
            latencies.append(latency_ms)
        print(f"[EXEC] {cmd['action']:25s} | frame={cmd['frame_seq']:3d} | latency={latency_ms:6.1f} ms")

async def run_async_benchmark():
    latencies = []
    await asyncio.gather(observe(5.0), listen(5.0), infer(5.0), execute(5.0, latencies))
    if latencies:
        print(f"\nAsync Decoupled Avg Latency: {sum(latencies)/len(latencies):.1f} ms (Target < 1000 ms)")

if __name__ == "__main__":
    asyncio.run(run_async_benchmark())