"""Puts files in an S3-compatible bucket and gets them back: AWS, Cloudflare R2, DigitalOcean Spaces, MinIO and others.

Only the few requests that assetcraft needs, signed as AWS has it (Signature Version 4), so that it takes no library. A bucket is always asked for by
its path, `<endpoint>/<bucket>/<key>`, which all of them know. Nothing here deletes.

Only Python's standard library.
"""
import datetime
import hashlib
import hmac
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlsplit

from .keys import NoKeys, keys_of, missing

TIMEOUT = 60  # seconds without an answer
TRIES = 3
AGAIN = (429, 500, 502, 503, 504)  # what's worth asking again for
TYPES = {".png": "image/png", ".webp": "image/webp", ".mp3": "audio/mpeg", ".opus": "audio/ogg", ".ogg": "audio/ogg", ".wav": "audio/wav",
         ".flac": "audio/flac", ".json": "application/json"}
FOR_GOOD = "public, max-age=31536000, immutable"  # what's in a file never changes, since its name says what that is


class Failed(Exception):
    """The bucket didn't do it, in words."""


class SameHost(urllib.request.HTTPRedirectHandler):
    """A signed request is for one host, so it never follows to another."""
    def redirect_request(self, *_):
        return None


OPEN = urllib.request.build_opener(SameHost).open


def sign(method, url, headers, body, keys, region, now):
    """The headers with what proves that these keys sent it."""
    parts, day, moment = urlsplit(url), now.strftime("%Y%m%d"), now.strftime("%Y%m%dT%H%M%SZ")
    sha256 = hashlib.sha256(body).hexdigest()
    all = {**headers, "host": parts.netloc, "x-amz-date": moment, "x-amz-content-sha256": sha256}
    if keys.token:
        all["x-amz-security-token"] = keys.token
    low = sorted((name.lower(), " ".join(str(value).split())) for name, value in all.items())
    names = ";".join(name for name, _ in low)
    asked = "\n".join([method, parts.path or "/", parts.query, *(f"{name}:{value}" for name, value in low), "", names, sha256])
    scope = f"{day}/{region}/s3/aws4_request"
    key = f"AWS4{keys.secret}".encode()
    for part in (day, region, "s3", "aws4_request"):
        key = hmac.new(key, part.encode(), hashlib.sha256).digest()
    text = "\n".join(["AWS4-HMAC-SHA256", moment, scope, hashlib.sha256(asked.encode()).hexdigest()])
    signature = hmac.new(key, text.encode(), hashlib.sha256).hexdigest()
    return {**all, "authorization": f"AWS4-HMAC-SHA256 Credential={keys.id}/{scope},SignedHeaders={names},Signature={signature}"}


def ask(method, url, headers=None, body=b"", keys=None, region="us-east-1"):
    """The status, the headers and what came back. What's wrong with the connection, or for now with the bucket, is tried again."""
    for n in range(TRIES):
        said = sign(method, url, headers or {}, body, keys, region, datetime.datetime.now(datetime.UTC)) if keys else dict(headers or {})
        said.pop("host", None)  # which Python sends by itself
        said["user-agent"] = "assetcraft"  # some refuse Python's own
        try:
            with OPEN(urllib.request.Request(url, body if method == "PUT" else None, said, method=method), timeout=TIMEOUT) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            with e:
                if e.code not in AGAIN or n == TRIES - 1:
                    return e.code, e.headers, e.read()
        except (OSError, urllib.error.URLError) as e:
            if n == TRIES - 1:
                raise Failed(f"{urlsplit(url).netloc} doesn't answer: {getattr(e, 'reason', e)}") from None
        time.sleep(2 ** n)


def why(status, body):
    """What a bucket says is wrong, which is XML."""
    text = body.decode("utf-8", "replace")
    found = [m[1] for tag in ("Code", "Message") if (m := re.search(f"<{tag}>(.*?)</{tag}>", text, re.S))]
    return f"{': '.join(found) or 'it was refused'} ({status})"


class Bucket:
    def __init__(self, dest, keys):
        self.dest, self.keys = dest, keys
        self.region = dest.region or "us-east-1"
        self.start = f"{(dest.endpoint or f'https://s3.{self.region}.amazonaws.com').rstrip('/')}/{quote(dest.bucket)}/"

    def ask(self, method, key, headers=None, body=b""):
        return ask(method, self.start + quote(key, safe="/-_.~"), headers, body, self.keys, self.region)

    # docqet:implements rule:hosted-files-never-change
    def put(self, key, data, sure=False):
        """Put it there, unless it's there already. Nothing is ever written over. With `sure`, one that's there is read, to see that it's the same."""
        status, headers, _ = self.ask("HEAD", key)
        if status == 200:
            if int(headers.get("Content-Length") or 0) != len(data) or sure and self.get(key) != data:
                raise Failed(f"{key} is there already, and isn't the same. Nothing there is written over, so delete it there first, and run this again")
            return False
        # Any other answer isn't known to mean that it isn't there: a key that may not list what's in a bucket gets a 403 for that too.
        more = {"x-amz-acl": "public-read"} if self.dest.public else {}
        status, _, body = self.ask("PUT", key, {"content-type": TYPES.get(Path(key).suffix, "application/octet-stream"),
                                                "cache-control": FOR_GOOD, **more}, data)
        if status not in (200, 201, 204):
            raise Failed(why(status, body))
        return True

    def takes_keys(self):
        """Whether the bucket takes the keys, by asking for a file that isn't there. False when it doesn't say, as with keys that may not list what's
        in it. It writes nothing, so whether they may do that isn't known yet."""
        status, _, body = self.ask("GET", "assetcraft-login")
        if status in (200, 404) and b"NoSuchBucket" not in body:
            return True
        if status == 403 and b"<Code>AccessDenied</Code>" in body:
            return False
        raise Failed(why(status, body))

    def get(self, key):
        """What's in it, or None when it isn't there."""
        status, _, body = self.ask("GET", key)
        return got(status, body)


def got(status, body):
    if status == 404:
        return None
    if status != 200:
        raise Failed(why(status, body))
    return body


def getter(dest):
    """What gets a file by its key: with the keys when they're here, or else from the address that everyone loads it from."""
    if keys := usable(dest):
        return Bucket(dest, keys).get
    if dest.url:
        return lambda key: got(*ask("GET", address(dest, key))[::2])
    raise Failed(f"it has no `url`, and {missing(dest)}")


def usable(dest):
    try:
        return keys_of(dest)
    except NoKeys as e:
        raise Failed(str(e)) from None


def address(dest, key):
    """Where everyone loads it from."""
    return f"{dest.url.rstrip('/')}/{quote(key, safe='/-_.~')}"
