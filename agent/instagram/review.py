"""Checks shared by the review and scheduling steps. Never execute lesson code here."""
import hashlib
import json
from pathlib import Path
from PIL import Image
from ..dsa.schemas import DSAPackage


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def fingerprint(paths, caption):
    if not 2 <= len(paths) <= 10 or not 0 < len(caption.strip()) <= 2200:
        raise ValueError("Invalid carousel length or caption")
    images = []
    for path in paths:
        if path.is_symlink() or not 0 < path.stat().st_size <= 8_000_000:
            raise ValueError("Invalid image file")
        with Image.open(path) as im:
            if im.format != "JPEG" or im.size != (1080, 1350):
                raise ValueError("Expected 1080 x 1350 JPEG")
            im.load()
        images.append(hashlib.sha256(path.read_bytes()).hexdigest())
    return digest([caption, images])


def inspect_episode(folder: Path, approved=False):
    from ..dsa.season import Daily, slug, lesson, caption
    raw = (folder / "package.json").read_bytes()
    posts = json.loads((folder / "posts.json").read_bytes())
    if json.loads(raw).get("series") == "DSA150":
        pkg = Daily.model_validate_json(raw)
        content = lesson(pkg.day)
        if folder.name != slug(pkg.day) or list(posts)!=["daily"] or len(posts["daily"]["images"])!=5:
            raise ValueError("Invalid daily carousel")
        if posts["daily"]["caption"] != caption(content):
            raise ValueError("Stale daily caption")
    else:
        pkg = DSAPackage.model_validate_json(raw)
        if pkg.verification.get("passed") is not True or pkg.status not in ("awaiting_approval","approved"):
            raise ValueError("Episode has not passed checks")
        if folder.name != f"{pkg.problem.number:03d}-{pkg.problem.slug}":
            raise ValueError("Folder name and episode disagree")
        if list(posts) not in (["challenge","walkthrough_1"],["challenge","walkthrough_1","walkthrough_2"]):
            raise ValueError("Unexpected post sequence")
        content = [pkg.problem.model_dump(),pkg.winners.model_dump()]
    hashes = {}
    for i,(name,post) in enumerate(posts.items(),1):
        files = [f"{i}_{name}/slide_{j:02d}.jpg" for j in range(1,len(post["images"])+1)]
        if [x.replace("\\","/") for x in post["images"]] != files:
            raise ValueError("Invalid slide paths or order")
        post["images"] = files
        paths = [folder/f for f in files]
        if any(not path.resolve().is_relative_to(folder.resolve()) for path in paths):
            raise ValueError("Slide outside episode")
        hashes[name] = fingerprint(paths, post["caption"])
    key = digest([content, hashes]) if isinstance(pkg,Daily) else digest([*content,hashes])
    if approved and (pkg.status!="approved" or not pkg.approved_by or pkg.approval_digest!=key):
        raise ValueError("Approval required for these exact slides and captions")
    return pkg, posts, key, hashes
