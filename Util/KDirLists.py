#!/usr/bin/env python3
#.SYNOPSIS
#    Creates a content list file to each subdirectory from the given directory
#    recursively.
#.DESCRIPTION
#    Browses the directory tree and saves the content of each folder to a file
#    named _nIndex.txt. Every entry is prefixed with the characters '\','TAB'.
#.PARAMETER TargetDirectory
#    Takes second argument of the command line as the begining of
#    the directory tree
#.EXAMPLE
#    python3 /path/to/dirLists.py /path/to/directory
#.NOTES
#    Date:    2022-12-05
#    Version: %VERSION-HASH%

import os
import sys

for root, dirs, files in os.walk(sys.argv[1]):
    for dr in dirs:
        dr = os.path.join(root, dr)
        open(os.path.join(dr, "_nIndex.txt"), "wt").write(
            "\r\n\\\t".join(f for f in os.listdir(dr) if f != "_nIndex.txt")
            )

