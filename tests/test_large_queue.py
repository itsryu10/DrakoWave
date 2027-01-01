import unittest

from playback_queue import PlaybackQueue, QueueItem


class LargeQueueTest(unittest.TestCase):
    def test_remove_block_including_playing_track(self):
        rows = [QueueItem(str(i), f"{i}.ogg", str(i)) for i in range(10000)]
        queue = PlaybackQueue(rows, 0)
        queue.edit(rows[5000:], playing=True)
        self.assertEqual(queue.current, rows[0])
        self.assertEqual(queue.visible, tuple(rows[5000:]))
        self.assertEqual(queue.successor, rows[5000].id)
        queue.step(1)
        self.assertEqual(queue.current, rows[5000])
