"""How a request to a bucket is signed, and what's done with each answer. The bucket itself is in tests/integration/test_destinations.py."""
import datetime
import io
import urllib.error

import pytest

from assetcraft.shared import bucket
from assetcraft.shared.destinations import Destination
from assetcraft.shared.keys import Keys

# The examples that AWS has in "Authenticating Requests: Using the Authorization Header", since the tests' own bucket takes any signature.
KEYS = Keys("AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")
MAY = datetime.datetime(2013, 5, 24, tzinfo=datetime.UTC)
CDN = Destination("cdn", "bog/{object}/{asset}", bucket="art", endpoint="https://s3.example.com")
SIGNED = {
    "getting": ("GET", "test.txt", {"Range": "bytes=0-9"}, b"", "f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41"),
    "putting": ("PUT", "test%24file.text", {"Date": "Fri, 24 May 2013 00:00:00 GMT", "x-amz-storage-class": "REDUCED_REDUNDANCY"},
                b"Welcome to Amazon S3.", "98ad721746da40c64f1a55b78f14c238d841ea1380cd77a1b5971af0ece108bd"),
}


@pytest.mark.parametrize("method, name, headers, body, signature", SIGNED.values(), ids=SIGNED)
def test_a_request_is_signed_as_aws_has_it(method, name, headers, body, signature):
    said = bucket.sign(method, f"https://examplebucket.s3.amazonaws.com/{name}", headers, body, KEYS, "us-east-1", MAY)
    assert said["authorization"].endswith(f"Signature={signature}")


def test_the_token_of_a_session_is_sent_and_signed():
    said = bucket.sign("GET", "https://art.s3.example.com/it", {}, b"", Keys("a", "b", "a token"), "us-east-1", MAY)
    assert said["x-amz-security-token"] == "a token" and "x-amz-security-token" in said["authorization"]


class Answer(io.BytesIO):
    def __init__(self, status, size=0):
        super().__init__(b"<Error><Code>No</Code></Error>")
        self.status, self.headers = status, {"Content-Length": size}


@pytest.fixture
def answers(monkeypatch):
    """A bucket that gives these answers, one after the other. Returns what it was asked."""
    def those(*given):
        asked, left = [], list(given)

        def answer(request, timeout):
            asked.append(request.get_method())
            status, size = left.pop(0)
            if status >= 400:
                raise urllib.error.HTTPError(request.full_url, status, "", {}, Answer(status))
            return Answer(status, size)
        monkeypatch.setattr(bucket, "OPEN", answer)
        monkeypatch.setattr(bucket.time, "sleep", lambda _: None)
        return asked
    return those


TAKES = {
    "it's not there": (404, "NoSuchKey", True), "keys that may not list": (403, "AccessDenied", False),
    "no such keys": (403, "InvalidAccessKeyId", None), "no such bucket": (404, "NoSuchBucket", None),
}


@pytest.mark.parametrize("status, code, takes", TAKES.values(), ids=TAKES)
def test_a_bucket_is_asked_whether_it_takes_the_keys(monkeypatch, status, code, takes):
    monkeypatch.setattr(bucket, "ask", lambda *_: (status, {}, f"<Error><Code>{code}</Code></Error>".encode()))
    if takes is None:
        with pytest.raises(bucket.Failed):
            bucket.Bucket(CDN, KEYS).takes_keys()
    else:
        assert bucket.Bucket(CDN, KEYS).takes_keys() is takes


PUT = {
    "it's new": ([(404, 0), (200, 0)], ["HEAD", "PUT"], True),
    "it's there": ([(200, 5)], ["HEAD"], False),
    "keys that may not look": ([(403, 0), (200, 0)], ["HEAD", "PUT"], True),
    "it was busy": ([(503, 0), (404, 0), (500, 0), (200, 0)], ["HEAD", "HEAD", "PUT", "PUT"], True),
}


@pytest.mark.parametrize("given, asked, new", PUT.values(), ids=PUT)
def test_a_file_is_put_there_once(answers, given, asked, new):
    seen = answers(*given)
    assert bucket.Bucket(CDN, KEYS).put("bog/toad/croak.mp3", b"croak") is new and seen == asked


@pytest.mark.parametrize("given", [[(200, 9)], [(404, 0), (403, 0)], [(503, 0)] * 6], ids=["another file is there", "it may not", "it stays busy"])
def test_what_could_not_be_put_there_is_said(answers, given):
    answers(*given)
    with pytest.raises(bucket.Failed):
        bucket.Bucket(CDN, KEYS).put("bog/toad/croak.mp3", b"croak")
