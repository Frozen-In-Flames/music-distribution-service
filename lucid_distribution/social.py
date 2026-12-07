"""Social distribution: the catalog-to-TikTok daily loop as a pipeline stage.

The design follows the DistroKid money map analysis (2026-12-06) of the
loop the founding artist named: one catalog song posted as a TikTok video
per day. The posting method inside the TikTok UI decides whether the post
pays. Attaching the sound from TikTok's own library is a library use and
pays through distribution at the full pass-through rate; uploading a
finished video with the audio baked in is user-generated content, which
pays less and only with fingerprinting enrollment. So the default and
enforced package shape is LIBRARY_SOUND, with the instruction written
into every package.

Video rendering plugs in through the VideoRenderer interface. Reactor is
the intended renderer. In v1 the only renderer is InterfaceOnlyRenderer:
the Reactor directory was not touched in this build, so no package may
claim a rendered video. The package is complete without one, because the
library-sound post does not require a rendered video to exist.
"""

import itertools
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum
from typing import Optional

EM_DASH = "\u2014"
FORBIDDEN_HASHTAGS = {"#darksynth"}

LIBRARY_SOUND_INSTRUCTION = (
    "Attach the sound from the TikTok library inside the TikTok UI. "
    "Do not upload a finished video with the audio baked in: a library "
    "attachment is the use that pays through distribution at the full "
    "pass-through rate, while baked in audio is user-generated content."
)

BAKED_IN_INSTRUCTION = (
    "This package uses baked in audio and is user-generated content. "
    "It only pays where fingerprinting enrollment covers the release."
)


class AudioMode(Enum):
    LIBRARY_SOUND = "LIBRARY_SOUND"
    BAKED_IN = "BAKED_IN"


@dataclass
class RenderResult:
    status: str
    detail: str


class InterfaceOnlyRenderer:
    """The v1 renderer: an honest placeholder at the Reactor plug-in point."""

    def render(self, track_title: str) -> RenderResult:
        return RenderResult(
            status="INTERFACE_ONLY",
            detail=(
                "Reactor plug-in point. Reactor is a shipped standalone tool; "
                "its connection to this pipeline is an interface in v1, not a "
                "render, so this package carries no rendered video."
            ),
        )


@dataclass
class PostPackage:
    package_id: str
    track_title: str
    artist_id: str
    platform: str
    audio_mode: AudioMode
    sound_instruction: str
    caption: str
    hashtags: tuple
    scheduled_date: date
    video_status: str
    renderer_note: Optional[str] = None


_seq = itertools.count(1)


def build_post_package(
    track_title: str,
    artist_id: str,
    scheduled_date: date,
    caption: str,
    hashtags=("#hiphop",),
    platform: str = "TikTok",
    audio_mode: AudioMode = AudioMode.LIBRARY_SOUND,
    renderer=None,
) -> PostPackage:
    if EM_DASH in caption:
        raise ValueError("captions follow the house style rule: no em dashes")
    lowered = {tag.lower() for tag in hashtags}
    bad = lowered & FORBIDDEN_HASHTAGS
    if bad:
        raise ValueError(f"forbidden hashtag for this catalog: {sorted(bad)}")
    if renderer is None:
        renderer = InterfaceOnlyRenderer()
    result = renderer.render(track_title=track_title)
    instruction = LIBRARY_SOUND_INSTRUCTION if audio_mode is AudioMode.LIBRARY_SOUND else BAKED_IN_INSTRUCTION
    return PostPackage(
        package_id=f"post-{next(_seq):03d}",
        track_title=track_title,
        artist_id=artist_id,
        platform=platform,
        audio_mode=audio_mode,
        sound_instruction=instruction,
        caption=caption,
        hashtags=tuple(hashtags),
        scheduled_date=scheduled_date,
        video_status=result.status,
        renderer_note=result.detail,
    )


class DailyLoopPlanner:
    """One catalog track per day, each as a complete post package."""

    def plan(self, track_titles, artist_id: str, start_date: date, caption_for=None) -> list:
        packages = []
        for offset, title in enumerate(track_titles):
            caption = caption_for(title) if caption_for else f"{title}. One song a day from the catalog."
            packages.append(
                build_post_package(
                    track_title=title,
                    artist_id=artist_id,
                    scheduled_date=start_date + timedelta(days=offset),
                    caption=caption,
                )
            )
        return packages
