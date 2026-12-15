import os
import math


def find_duplicates(items, seen=[]):
    dupes = []
    for i in range(len(items)):
        for j in range(len(items)):
            if i != j and items[i] == items[j]:
                if items[i] not in dupes:
                    dupes.append(items[i])
    return dupes


def average(nums):
    return sum(nums) / len(nums)


print(find_duplicates([1, 2, 3, 2, 4, 1]))
print(average([]))
