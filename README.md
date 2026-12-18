# Real-Time (<1s) Computer-Use Agent Prototype

A decoupled, 4-loop asynchronous computer-use agent architecture designed to eliminate sequential perception-inference-execution bottlenecks and keep end-to-end latency **well under 1 second**—without modifying the underlying multimodal model.

Built for the **Scogo AI Real-Time Computer-Use Agent Engineering Challenge**.

---

## 📊 Benchmark Results

| Metric | Target | Decoupled Async 4-Loop (Ours) | Notes |
| :--- | :--- | :--- | :--- |
| **Average End-to-End Latency** | `< 1,000 ms` | **`194.8 ms`** | **5.1× faster than target** |
| **Screen Stream Rate** | `30 FPS` | `30 FPS` | Non-blocking overwrite slot |
| **Backpressure Handling** | No queue buildup | **Single-slot overwrite (`LatestFrameSlot`)** | Always consumes newest frame |
| **Stale UI Protection** | Zero bad clicks | **Perceptual hash (`phash`) gate** | Drops click if UI drifted mid-inference |
| **Mid-Sentence Override** | Instant cancel | **`intent_epoch` cancellation** | Flushes outdated generations |
| **Inference Credit Saving** | Gate idle frames | **Event-driven change gate** | Only wakes `infer()` on screen/voice change |

---

## 🏗️ Architecture: 4 Decoupled Async Loops

Instead of the traditional blocking sequential loop (`screenshot → model → wait → click → repeat`), all four stages run concurrently via `asyncio.gather()`:

1. **`observe()` (30 FPS):** Continuously captures screen frames and overwrites a single-slot buffer (`latest_frame`), setting `state_event` only when the UI meaningfully changes.
2. **`listen()` (Streaming STT):** Updates the user's `intent` in real time and increments a monotonic `intent_epoch` on every override.
3. **`infer()` (Async Streaming VLM):** Wakes only on state changes, snapshots `(frame_seq, phash, intent_epoch)`, and aborts immediately if `intent_epoch` changes mid-generation.
4. **`execute()` (Freshness-Checked Actuation):** Re-checks both `intent_epoch` and `phash` right before acting; drops stale commands instead of executing bad clicks.

---

## 🧠 Engineering Answers to the 4 Core Challenges

1. **Backpressure (30 FPS screen vs. 2 FPS model):**  
   Uses a **single-slot overwrite buffer (`LatestFrameSlot`)** instead of a FIFO queue. Frames arriving while inference is busy simply replace the unread slot and increment `frame_seq`. Zero queue buildup, zero stale-frame backlog.
2. **UI changes while the model generates click coordinates:**  
   Tags every inference request with `(frame_seq, frame_phash, target_region_hash)`. Right before `execute()` clicks `(x, y)`, it checks the current frame hash. If the UI changed beyond threshold, the click is **dropped as stale** and a fresh inference pass runs.
3. **User changes instruction mid-sentence:**  
   Attaches a monotonic `intent_epoch` to every streaming STT update. The instant `listen()` detects a new semantic intent (or barge-in VAD event), it bumps `intent_epoch`, **cancels the in-flight generation**, and discards any queued actions from the old epoch.
4. **Staying continuously aware without burning inference credits:**  
   Uses **two-stage gating**: cheap local perception (frame-diff / SSIM + local VAD) runs continuously, while expensive VLM inference is triggered **only** when `(delta_ssim > threshold)` OR `(new_voice_intent)` arrives.

---

## 🚀 How to Run

```bash
python main.py
```

### Sample Output
```text
[EXEC] observe_noop              | frame= 10 | latency= 187.7 ms
[EXEC] click search              | frame= 18 | latency= 215.9 ms
[EXEC] click search              | frame= 22 | latency= 218.3 ms
[EXEC] click search              | frame= 30 | latency= 189.0 ms
[EXEC] wait no click settings    | frame= 50 | latency= 185.9 ms
[EXEC] wait no click settings    | frame= 60 | latency= 188.5 ms
[EXEC] scroll down               | frame= 80 | latency= 190.1 ms
[EXEC] scroll down               | frame= 90 | latency= 188.3 ms
[EXEC] scroll down               | frame=100 | latency= 189.5 ms

Async Decoupled Avg Latency: 194.8 ms (Target < 1000 ms)
```

---

## 👤 Author
**Shakeel Ahmed** — Electrical Engineer & Real-Time Edge AI Researcher  
GitHub: [github.com/ShakeelAhmed-NeuroAI](https://github.com/ShakeelAhmed-NeuroAI) | ORCID: [0009-0006-2566-1616](https://orcid.org/0009-0006-2566-1616)