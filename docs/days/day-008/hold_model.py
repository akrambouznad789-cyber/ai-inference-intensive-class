"""Hold a model file in this process's memory until the process is killed.

A stand-in for the load step of an inference engine: read every byte of the
weights into the process's own RAM, say so, then wait. It runs inside Linux.

Usage: python3 hold_model.py ~/models/llama3.2-3b.gguf
"""
import os
import sys
import time

READ_CHUNK_BYTES = 64 * 1024 * 1024

model_path = os.path.expanduser(sys.argv[1])
model_size_bytes = os.path.getsize(model_path)
weights_in_memory = bytearray(model_size_bytes)
weights_view = memoryview(weights_in_memory)

load_started = time.perf_counter()
with open(model_path, "rb", buffering=0) as model_file:
    bytes_read = 0
    while bytes_read < model_size_bytes:
        bytes_read += model_file.readinto(weights_view[bytes_read:bytes_read + READ_CHUNK_BYTES])
        # Linux also keeps a copy of what it reads in its file cache. Drop it as we go,
        # so the RAM holds one copy of the weights: the one inside this process.
        os.posix_fadvise(model_file.fileno(), 0, bytes_read, os.POSIX_FADV_DONTNEED)
load_seconds = time.perf_counter() - load_started

print(f"loaded {bytes_read} bytes in {load_seconds:.2f} s, PID {os.getpid()}", flush=True)
while True:
    time.sleep(60)    # hold the weights; `kill PID` ends the process and frees them
