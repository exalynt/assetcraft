#!/bin/sh
# Runs in ministack once it's up: creates the tests' bucket unless it's already
# there.
awslocal s3api head-bucket --bucket assetcraft 2>/dev/null || awslocal s3 mb s3://assetcraft
