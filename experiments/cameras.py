"""Enumerate Windows capture devices in DirectShow order, then probe with OpenCV."""
import argparse
import ctypes as c
import json
from pathlib import Path
from time import perf_counter,time_ns
from uuid import UUID
import cv2 as cv
import numpy as np


def directshow_names():
    # The OpenCV DSHOW backend enumerates CLSID_VideoInputDeviceCategory.
    ole = c.windll.ole32
    ptr = c.c_void_p
    def guid(value):
        return c.create_string_buffer(UUID(value).bytes_le)

    def call(obj, slot, *args):
        vtable = c.cast(obj,c.POINTER(c.POINTER(ptr))).contents
        method = c.WINFUNCTYPE(c.c_long,ptr,*([ptr]*len(args)))(vtable[slot])
        return method(obj,*args)

    hr = ole.CoInitialize(None)
    devices, enum = ptr(),ptr()
    names = []
    try:
        result = ole.CoCreateInstance(guid("62BE5D10-60EB-11D0-BD3B-00A0C911CE86"),None,1,
                                      guid("29840822-5B84-11D0-BD3B-00A0C911CE86"),c.byref(devices))
        if result:
            raise OSError("DirectShow enumeration failed",result)
        category = guid("860BB310-5D01-11D0-BD3B-00A0C911CE86")
        if call(devices,3,category,c.byref(enum),None)!=0:
            return []
        moniker = ptr()
        while call(enum,3,1,c.byref(moniker),None)==0:
            bag = ptr()
            name = "unknown"
            try:
                iid = guid("55272A00-42CB-11CE-8135-00AA004BB851")
                if call(moniker,9,None,None,iid,c.byref(bag))==0:
                    var = c.create_string_buffer(24)
                    if call(bag,3,c.c_wchar_p("FriendlyName"),var,None)==0:
                        if c.c_ushort.from_buffer(var).value==8:
                            name = c.wstring_at(ptr.from_buffer(var,8).value)
                        c.windll.oleaut32.VariantClear(var)
            finally:
                if bag:
                    call(bag,2)
                call(moniker,2)
            names.append(name)
        return names
    finally:
        if enum:
            call(enum,2)
        if devices:
            call(devices,2)
        if hr>=0:
            ole.CoUninitialize()


def probe(index,backend,count):
    cap = cv.VideoCapture(index, getattr(cv,"CAP_"+backend))
    data = dict(index=index,backend=backend,opened=cap.isOpened())
    try:
        if not cap.isOpened():
            return data
        data["default"] = [cap.get(k) for k in (3,4,5)]
        data["accepted"] = [cap.set(k,v) for k,v in ((3,1280),(4,720),(5,30))]
        data["reported"] = [cap.get(k) for k in (3,4,5)]
        stamps,changes = [],[]
        previous = None
        for _ in range(count+1):
            ok,frame = cap.read()
            if not ok or frame is None:
                break
            stamps.append(perf_counter())
            small = cv.resize(frame,(160,90),interpolation=cv.INTER_AREA)
            if previous is not None:
                changes.append(float(cv.absdiff(previous,small).mean()))
            previous = small
        data["frames"] = len(stamps)
        if changes:
            intervals = np.diff(stamps)
            data.update(delivered=list(frame.shape) if frame is not None else None,
                        fps=len(intervals)/sum(intervals),
                        interval_ms_p50_p95_max=(1000*np.percentile(intervals,[50,95,100])).tolist(),
                        identical=sum(x==0 for x in changes),mean_change=float(np.mean(changes)),
                        brightness=float(previous.mean()),spatial_std=previous.std(axis=(0,1)).tolist())
        return data
    finally:
        cap.release()


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--probe",type=int)
    parser.add_argument("--backend",choices=["DSHOW","MSMF"],default="DSHOW")
    parser.add_argument("--count",type=int,default=90)
    args = parser.parse_args()
    devices = directshow_names()
    print("DirectShow",dict(enumerate(devices)),flush=True)
    root = Path("results/live_camera")
    root.mkdir(exist_ok=True,parents=True)
    (root/"devices.json").write_text(json.dumps(devices,indent=2))
    if args.probe is not None:
        data = probe(args.probe,args.backend,args.count)
        print(data)
        (root/f"{args.backend}_{args.probe}_{time_ns()}.json").write_text(json.dumps(data,indent=2))
