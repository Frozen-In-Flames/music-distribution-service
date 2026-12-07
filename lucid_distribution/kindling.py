"""Kindling model registry: one custom model per artist, owned by the artist.

Principles enforced here, from GOAL.md:
- The artist owns their model. Ownership is set at registration and no
  operation in this module transfers it. Lapse does not change it.
- Annual fine-tune cadence (principle 6): a fine-tune is refused before a
  full year of catalog has accumulated, so the service never ships a weak
  model trained on scraps.
- Lapse pauses evolution (principle 2): fine-tuning and the renewal
  generative review are evolution, and both refuse while an account is
  lapsed. The model itself stays exactly where it was, and stays theirs.
- Renewal is a generative review (principle 7): the review manifest queues
  a cover and a remaster render for every full album in the model's
  catalog snapshot, so the artist judges the new model on their own
  albums. Rendering itself executes inside Kindling; the jobs here are
  queued for that render, which is why their status says so.
"""

import itertools
from dataclasses import dataclass, field
from datetime import date, timedelta

from .catalog import Release, ReleaseType
from .principles import ArtistAccount, SubscriptionStatus

ANNUAL_CYCLE_DAYS = 365


class EvolutionPausedError(RuntimeError):
    pass


class FineTuneNotDueError(RuntimeError):
    pass


@dataclass
class KindlingModel:
    model_id: str
    artist_id: str
    owner_id: str
    version: int
    created_on: date
    last_fine_tune_on: date
    release_ids: list = field(default_factory=list)


@dataclass
class FineTuneRecord:
    model_id: str
    from_version: int
    to_version: int
    on_date: date
    releases_considered: int


@dataclass
class ReviewJob:
    release_id: str
    release_title: str
    kind: str  # COVER or REMASTER
    status: str = "QUEUED_FOR_KINDLING_RENDER"


@dataclass
class RenewalReview:
    model_id: str
    artist_id: str
    generated_on: date
    model_version: int
    jobs: list = field(default_factory=list)


class KindlingRegistry:
    def __init__(self):
        self._models: dict[str, KindlingModel] = {}
        self._seq = itertools.count(1)

    def register_model(self, artist_id: str, on_date: date, release_ids=()) -> KindlingModel:
        model = KindlingModel(
            model_id=f"kindling-{next(self._seq):03d}",
            artist_id=artist_id,
            owner_id=artist_id,
            version=1,
            created_on=on_date,
            last_fine_tune_on=on_date,
            release_ids=list(release_ids),
        )
        self._models[artist_id] = model
        return model

    def get_model(self, artist_id: str) -> KindlingModel:
        return self._models[artist_id]

    def fine_tune_due(self, model: KindlingModel, as_of: date) -> bool:
        return as_of >= model.last_fine_tune_on + timedelta(days=ANNUAL_CYCLE_DAYS)

    def run_annual_fine_tune(
        self, model: KindlingModel, account: ArtistAccount, as_of: date
    ) -> FineTuneRecord:
        if account.status is SubscriptionStatus.LAPSED:
            raise EvolutionPausedError(
                "Kindling evolution is paused while the account is lapsed. "
                "The model stays at its last yearly state and stays the artist's."
            )
        if not self.fine_tune_due(model, as_of):
            raise FineTuneNotDueError(
                "a full year of catalog must accumulate before the annual "
                "fine-tune, so the updated model is never a weak one"
            )
        record = FineTuneRecord(
            model_id=model.model_id,
            from_version=model.version,
            to_version=model.version + 1,
            on_date=as_of,
            releases_considered=len(model.release_ids),
        )
        model.version += 1
        model.last_fine_tune_on = as_of
        return record

    def generate_renewal_review(
        self,
        model: KindlingModel,
        account: ArtistAccount,
        releases: list,
        on_date: date,
    ) -> RenewalReview:
        if account.status is SubscriptionStatus.LAPSED:
            raise EvolutionPausedError(
                "the renewal generative review is part of evolution and is "
                "paused while the account is lapsed"
            )
        by_id = {release.release_id: release for release in releases}
        jobs = []
        for release_id in model.release_ids:
            release = by_id.get(release_id)
            if release is None or release.release_type is not ReleaseType.ALBUM:
                continue
            for kind in ("COVER", "REMASTER"):
                jobs.append(ReviewJob(release_id=release.release_id, release_title=release.title, kind=kind))
        return RenewalReview(
            model_id=model.model_id,
            artist_id=model.artist_id,
            generated_on=on_date,
            model_version=model.version,
            jobs=jobs,
        )
