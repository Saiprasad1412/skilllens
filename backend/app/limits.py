"""Cap worker memory before parsing any untrusted bytes."""

import os


def constrain():
    limit = (256 if os.getenv("SKILLLENS_HOSTED") == "1" else 768) * 1024**2
    if os.name == "nt":
        import ctypes as ct
        from ctypes import wintypes as win

        class Basic(ct.Structure):
            _fields_ = [
                ("process_time", ct.c_longlong),
                ("job_time", ct.c_longlong),
                ("flags", win.DWORD),
                ("min_ws", ct.c_size_t),
                ("max_ws", ct.c_size_t),
                ("processes", win.DWORD),
                ("affinity", ct.c_size_t),
                ("priority", win.DWORD),
                ("scheduling", win.DWORD),
            ]

        class Extended(ct.Structure):
            _fields_ = [
                ("basic", Basic),
                ("io", ct.c_ulonglong * 6),
                ("memory", ct.c_size_t),
                ("other", ct.c_size_t * 3),
            ]

        dll = ct.WinDLL("kernel32", use_last_error=True)
        dll.CreateJobObjectW.restype = win.HANDLE
        dll.GetCurrentProcess.restype = win.HANDLE
        dll.SetInformationJobObject.argtypes = [
            win.HANDLE,
            ct.c_int,
            ct.c_void_p,
            win.DWORD,
        ]
        dll.AssignProcessToJobObject.argtypes = [win.HANDLE, win.HANDLE]
        job = dll.CreateJobObjectW(None, None)
        info = Extended()
        info.basic.flags = 0x100
        info.memory = limit
        if (
            not job
            or not dll.SetInformationJobObject(job, 9, ct.byref(info), ct.sizeof(info))
            or not dll.AssignProcessToJobObject(job, dll.GetCurrentProcess())
        ):
            raise ct.WinError(ct.get_last_error())
        # The kernel releases the job handle when this single-use process exits.
    else:
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
