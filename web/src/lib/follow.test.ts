import { afterEach, beforeEach, expect, test, vi } from 'vitest'

import { EVERY_MS, GIVE_UP_MS, follow } from './follow'

class FakePage extends EventTarget {
  hidden = false

  show(visible: boolean) {
    this.hidden = !visible
    this.dispatchEvent(new Event('visibilitychange'))
  }
}

beforeEach(() => void vi.useFakeTimers())
afterEach(() => void vi.useRealTimers())

function start(load: () => Promise<{ score: number }>, page = new FakePage()) {
  const onNews = vi.fn<(news: { score: number }) => void>()
  const stop = follow({ score: 1 }, load, onNews, page)
  return { onNews, page, stop }
}

const same = () => vi.fn<() => Promise<{ score: number }>>(async () => ({ score: 1 }))

/** An answer that takes a second to arrive. */
const slow = () =>
  new Promise<{ score: number }>((resolve) => setTimeout(resolve, 1000, { score: 2 }))

test('reports a changed copy once and stops looking', async () => {
  const load = vi.fn<() => Promise<{ score: number }>>(async () => ({ score: 2 }))
  const { onNews } = start(load)

  await vi.advanceTimersByTimeAsync(EVERY_MS * 5)

  expect(onNews).toHaveBeenCalledExactlyOnceWith({ score: 2 })
  expect(load).toHaveBeenCalledTimes(1)
})

test('an unchanged copy is not news, and it keeps looking', async () => {
  const load = same()
  const { onNews } = start(load)

  await vi.advanceTimersByTimeAsync(EVERY_MS * 3)

  expect(onNews).not.toHaveBeenCalled()
  expect(load).toHaveBeenCalledTimes(3)
})

test('gives up on a game nobody is scoring', async () => {
  const load = same()
  start(load)

  await vi.advanceTimersByTimeAsync(GIVE_UP_MS * 4)

  expect(load).toHaveBeenCalledTimes(GIVE_UP_MS / EVERY_MS)
})

test('a hidden page asks for nothing, and coming back asks at once', async () => {
  const load = same()
  const { page } = start(load)

  page.show(false)
  await vi.advanceTimersByTimeAsync(EVERY_MS * 5)
  expect(load).not.toHaveBeenCalled()

  page.show(true)
  await vi.advanceTimersByTimeAsync(0)
  expect(load).toHaveBeenCalledTimes(1)
})

test('coming back resumes after it gave up', async () => {
  const load = same()
  const { page } = start(load)
  await vi.advanceTimersByTimeAsync(GIVE_UP_MS * 2)
  load.mockClear()

  page.show(false)
  page.show(true)
  await vi.advanceTimersByTimeAsync(EVERY_MS)

  expect(load).toHaveBeenCalledTimes(2)
})

test('a failed look is not the last one', async () => {
  const load = same()
  load.mockRejectedValueOnce(new Error('offline'))
  start(load)

  await vi.advanceTimersByTimeAsync(EVERY_MS * 2)

  expect(load).toHaveBeenCalledTimes(2)
})

test('an answer that arrives after stopping is ignored', async () => {
  const { onNews, stop } = start(slow)
  await vi.advanceTimersByTimeAsync(EVERY_MS)

  stop()
  await vi.advanceTimersByTimeAsync(EVERY_MS)

  expect(onNews).not.toHaveBeenCalled()
})
