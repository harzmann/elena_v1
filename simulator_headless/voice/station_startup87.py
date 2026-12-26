"""Copyright (c) 2026 Joerg Harzmann. Bounded microphone startup reserve, independent of call control."""


class MicrophoneStartup:
    def __init__(self,target=22):
        if type(target) is not int or not 9<=target<=24:raise ValueError('Invalid microphone startup reserve')
        self.target=target;self.context=None;self.first=None;self.waiting=False
        self.wait_frames=0;self.starts=0;self.max_wait_us=0
        self.min_start_queued=None;self.timed_starts=0

    def ready(self,enabled,full,epoch,queued,now_us):
        if not enabled:
            self.context=None;self.first=None;self.waiting=False;return False
        context=(full,epoch)
        if context!=self.context:
            self.context=context;self.first=None;self.waiting=full and self.target>9
        if not self.waiting:return True
        if self.first is None and queued:self.first=now_us&0xffffffff
        elapsed=((now_us-self.first)&0xffffffff) if self.first is not None else 0
        if queued>=self.target or self.first is not None and elapsed>=(self.target-1)*20000:
            self.min_start_queued=queued if self.min_start_queued is None else min(self.min_start_queued,queued)
            self.timed_starts+=int(queued<self.target)
            self.waiting=False;self.starts+=1;self.max_wait_us=max(self.max_wait_us,elapsed);return True
        self.wait_frames+=1;return False
