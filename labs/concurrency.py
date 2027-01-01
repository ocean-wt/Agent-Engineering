import asyncio
from time import perf_counter


async def read(name, delay, trace):
    trace.append(("start", name))
    try:
        await asyncio.sleep(delay)
        trace.append(("done", name))
        return name
    except asyncio.CancelledError:
        trace.append(("cancel", name))
        raise
    finally:
        trace.append(("cleanup", name))


async def run(delays, parallel=True):
    trace = []
    start = perf_counter()
    if parallel:
        results = await asyncio.gather(
            *(read(k, v, trace) for k, v in delays.items()))
    else:
        results = []
        for k, v in delays.items():
            results.append(await read(k, v, trace))
    return results, trace, perf_counter() - start


async def cancel_one():
    trace = []
    task = asyncio.create_task(read("A", 60, trace))
    await asyncio.sleep(0)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        trace.append(("joined", "A"))
    return trace


if __name__ == "__main__":
    for parallel in (False, True):
        names, events, seconds = asyncio.run(run({"A": .3, "B": .1, "C": .2}, parallel))
        print(names, [k for event, k in events if event == "done"], round(seconds, 3))
    print(asyncio.run(cancel_one()))
