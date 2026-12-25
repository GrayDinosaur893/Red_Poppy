"""Periodic Resource Telemetry Monitor (psutil + nvidia-smi) & Bottleneck Detector."""
import subprocess
import threading
import time
from pathlib import Path
import psutil

from intelligence.memory.db import DB_PATH, get_conn, init_db


def _gpu_sample() -> dict:
    """Query nvidia-smi honestly; return None values if unavailable."""
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"],
            text=True, timeout=3, stderr=subprocess.DEVNULL,
        ).strip()
        parts = [float(x.strip()) for x in out.splitlines()[0].split(",")]
        return {"vram_used_mb": parts[0], "vram_total_mb": parts[1], "gpu_util_pct": parts[2], "gpu_temp_c": parts[3]}
    except Exception:
        return {"vram_used_mb": None, "vram_total_mb": None, "gpu_util_pct": None, "gpu_temp_c": None}


class PerformanceSampler:
    """Lightweight periodic background sampler during rendering."""

    def __init__(self, render_id: str, interval_s: float = 0.5, db_path: Path = DB_PATH):
        self.render_id = render_id
        self.interval_s = interval_s
        self.db_path = db_path
        self._stop = threading.Event()
        self._thread = None
        self.samples: list[dict] = []
        self.t0 = 0.0
        self.t1 = 0.0

    def _loop(self):
        while not self._stop.is_set():
            vm = psutil.virtual_memory()
            gpu = _gpu_sample()
            s = {
                "render_id": self.render_id,
                "ts": time.time(),
                "ram_used_mb": round(vm.used / (1024 * 1024), 1),
                "ram_pct": round(vm.percent, 1),
                "cpu_pct": round(psutil.cpu_percent(interval=None), 1),
                **gpu,
            }
            self.samples.append(s)
            self._stop.wait(self.interval_s)

    def start(self):
        init_db(self.db_path)
        psutil.cpu_percent(interval=None)
        self.t0 = time.perf_counter()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop_and_save(self) -> dict:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
        self.t1 = time.perf_counter()
        # Ensure at least one genuine live sample exists even for fast ops
        if not self.samples:
            vm = psutil.virtual_memory()
            gpu = _gpu_sample()
            self.samples.append({
                "render_id": self.render_id, "ts": time.time(),
                "ram_used_mb": round(vm.used / (1024 * 1024), 1),
                "ram_pct": round(vm.percent, 1),
                "cpu_pct": round(psutil.cpu_percent(interval=None), 1),
                **gpu,
            })

        with get_conn(self.db_path) as conn:
            conn.executemany(
                """INSERT INTO performance_samples
                   (render_id, ts, ram_used_mb, ram_pct, cpu_pct, vram_used_mb, vram_total_mb, gpu_util_pct, gpu_temp_c)
                   VALUES (:render_id, :ts, :ram_used_mb, :ram_pct, :cpu_pct, :vram_used_mb, :vram_total_mb, :gpu_util_pct, :gpu_temp_c)""",
                self.samples,
            )

        vrams = [s["vram_used_mb"] for s in self.samples if s["vram_used_mb"] is not None]
        gpus = [s["gpu_util_pct"] for s in self.samples if s["gpu_util_pct"] is not None]
        temps = [s["gpu_temp_c"] for s in self.samples if s["gpu_temp_c"] is not None]
        summary = {
            "duration_s": round(self.t1 - self.t0, 3),
            "sample_count": len(self.samples),
            "peak_ram_mb": max(s["ram_used_mb"] for s in self.samples),
            "avg_cpu_pct": round(sum(s["cpu_pct"] for s in self.samples) / len(self.samples), 1),
            "peak_vram_mb": max(vrams) if vrams else None,
            "vram_total_mb": self.samples[-1].get("vram_total_mb"),
            "avg_gpu_util_pct": round(sum(gpus) / len(gpus), 1) if gpus else None,
            "peak_gpu_temp_c": max(temps) if temps else None,
        }
        summary["bottlenecks"] = detect_bottlenecks(summary)
        return summary


def detect_bottlenecks(perf: dict) -> list[dict]:
    out = []
    if perf.get("peak_vram_mb") and perf.get("vram_total_mb"):
        frac = perf["peak_vram_mb"] / perf["vram_total_mb"]
        if frac >= 0.85:
            out.append({"type": "VRAM_PRESSURE", "severity": "High", "evidence": f"Peak VRAM {perf['peak_vram_mb']:.0f}/{perf['vram_total_mb']:.0f} MiB ({frac*100:.1f}%)"})
    if perf.get("avg_gpu_util_pct") is not None and perf["avg_gpu_util_pct"] >= 90:
        out.append({"type": "GPU_BOUND", "severity": "Medium", "evidence": f"Average GPU utilization {perf['avg_gpu_util_pct']:.1f}%"})
    if perf.get("avg_cpu_pct") is not None and perf["avg_cpu_pct"] >= 85:
        out.append({"type": "CPU_BOUND", "severity": "Medium", "evidence": f"Average CPU utilization {perf['avg_cpu_pct']:.1f}%"})
    return out
