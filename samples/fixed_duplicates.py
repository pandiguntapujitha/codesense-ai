from collections import Counter


def find_duplicates(items):
    return [x for x, n in Counter(items).items() if n > 1]


def average(nums):
    if not nums:
        raise ValueError("average() of empty list")
    return sum(nums) / len(nums)


print(find_duplicates([1, 2, 3, 2, 4, 1]))
