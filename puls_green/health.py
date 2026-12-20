"""Read-only local diagnostics. No Supervisor token, disk history or telemetry."""
from collections import deque
from pathlib import Path
import shutil
import time
import threading


def read_cpu():
    with open('/proc/stat') as f:
        row = f.readline().split()
    if row[0] != 'cpu' or len(row) < 6:
        raise ValueError()
    fields = list(map(int, row[1:9]))
    return sum(fields), fields[3] + fields[4]


def read_memory(path, key):
    with open(path) as f:
        for line in f:
            if line.startswith(key + ':'):
                return int(line.split()[1]) / 1024
    raise ValueError()


def optional(fn, *args):
    try:
        return fn(*args)
    except (OSError, ValueError, IndexError):
        return None


def usage(old, new):
    if not old or not new:
        return None
    total = new[0] - old[0]
    idle = new[1] - old[1]
    if total <= 0 or not 0 <= idle <= total:
        return None
    return 100 * (total - idle) / total


def sample(previous):
    current = (optional(read_cpu), time.monotonic(), time.process_time())
    cpu = usage(previous[0], current[0]) if previous else None
    own = None
    if previous and current[1] > previous[1]:
        own = 100 * (current[2] - previous[2]) / (current[1] - previous[1])
    disk = optional(shutil.disk_usage, '/data')
    return current, dict(cpu=cpu, available=optional(read_memory,'/proc/meminfo','MemAvailable'),
                         process=own, rss=optional(read_memory,'/proc/self/status','VmRSS'),
                         disk=disk.free / 2**30 if disk else None)


# Trigger and recovery thresholds use percent, MiB and GiB respectively.
LIMITS = {'cpu':(85,70,1), 'available':(400,600,-1), 'process':(10,5,1),
          'rss':(128,96,1), 'disk':(1,1.5,-1)}
LABELS = dict(cpu='Høy system-CPU',available='Lite ledig minne',process='Høy Puls-CPU',
              rss='Høyt Puls-minne',disk='Lite diskplass')


class Monitor:
    def __init__(self):
        self.samples = deque(maxlen=1440)
        self.hot = {k:0 for k in LIMITS}
        self.cool = 0
        self.active = set()
        self.last = None
        self.report = {}

    def observe(self, row, now):
        self.samples.append((now,row))
        while self.samples and self.samples[0][0] <= now-86400:
            self.samples.popleft()
        old = self.active.copy()
        for k,(limit,_,sign) in LIMITS.items():
            v = row[k]
            high = v is not None and v*sign >= limit*sign
            self.hot[k] = self.hot[k]+1 if high else 0
            if self.hot[k] >= 3:
                self.active.add(k)
        recovered = self.active and all(
            row[k] is not None and row[k]*sign <= threshold*sign
            for k,(_,threshold,sign) in LIMITS.items() if k in self.active)
        self.cool = self.cool+1 if recovered else 0
        if self.cool >= 5:
            self.active.clear()
            self.cool = 0
        reasons = [LABELS[k] for k in sorted(self.active)]
        if self.active != old:
            print('Puls:', ', '.join(reasons) or 'Normal drift')
            if reasons:
                self.last = now
        extremes = {}
        for k,(_,_,sign) in LIMITS.items():
            op = max if sign == 1 else min
            extremes[k] = op((r[k] for _,r in self.samples if r[k] is not None),default=None)
        self.report = dict(at=now, since=self.samples[0][0], current=row, extremes=extremes,
                           reasons=reasons, last=self.last, count=len(self.samples))

    def reduced(self):
        return bool(self.report.get('reasons'))

    def run(self):
        previous = None
        while True:
            try:
                previous,row = sample(previous)
                self.observe(row,int(time.time()))
            except Exception as exc:
                print('Målefeil:',type(exc).__name__)
            time.sleep(60)


monitor = Monitor()
