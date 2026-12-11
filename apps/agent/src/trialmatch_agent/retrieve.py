"""Candidate retrieval: hybrid search of the trials index, filtered on age and sex."""

from qdrant_client import QdrantClient
from qdrant_client import models as qm

from trialmatch_agent.encoders.protocols import DenseEncoder, SparseEncoder
from trialmatch_agent.models import PatientProfile, PatientSex, Trial, TrialSex
from trialmatch_agent.qdrant.client import qdrant_retrying
from trialmatch_agent.qdrant.collection import ALIAS, DENSE_VECTOR, SPARSE_VECTOR

CANDIDATES = 50
# Deeper than CANDIDATES because RRF can lift a trial that several queries
# rank just outside the top CANDIDATES above one that a single query ranks first.
PREFETCH_DEPTH = 100


def retrieve(
    qdrant: QdrantClient,
    profile: PatientProfile,
    *,
    dense: DenseEncoder,
    sparse: SparseEncoder,
) -> list[Trial]:
    """The top CANDIDATES trials for profile, best first, by RRF over every query."""
    queries = profile.search_queries
    prefetch = [
        qm.Prefetch(query=vector, using=using, limit=PREFETCH_DEPTH)
        for using, vectors in (
            (DENSE_VECTOR, dense.embed_queries(queries)),
            (SPARSE_VECTOR, sparse.embed_queries(queries)),
        )
        for vector in vectors
    ]
    # Qdrant pushes the top-level filter down into every prefetch, so each
    # prefetch's limit counts only trials that pass it.
    response = qdrant_retrying()(
        qdrant.query_points,
        ALIAS,
        prefetch=prefetch,
        query=qm.FusionQuery(fusion=qm.Fusion.RRF),
        query_filter=_eligibility_filter(profile),
        limit=CANDIDATES,
        with_payload=True,
    )
    return [Trial.model_validate(point.payload) for point in response.points]


def _eligibility_filter(profile: PatientProfile) -> qm.Filter:
    conditions: list[qm.Condition] = []
    age = profile.age_years
    if age is not None:
        # CT.gov's "17 Years" maximum admits a patient until their 18th
        # birthday, so the maximum is compared with whole completed years.
        conditions += [
            _no_limit_or("min_age_years", qm.Range(lte=age)),
            _no_limit_or("max_age_years", qm.Range(gte=int(age))),
        ]
    if profile.sex in (PatientSex.FEMALE, PatientSex.MALE):
        accepted = [TrialSex(profile.sex), TrialSex.ALL]
        conditions.append(qm.FieldCondition(key="sex", match=qm.MatchAny(any=accepted)))
    return qm.Filter(must=conditions)


def _no_limit_or(field: str, within: qm.Range) -> qm.Filter:
    return qm.Filter(
        should=[
            qm.IsNullCondition(is_null=qm.PayloadField(key=field)),
            qm.FieldCondition(key=field, range=within),
        ]
    )
