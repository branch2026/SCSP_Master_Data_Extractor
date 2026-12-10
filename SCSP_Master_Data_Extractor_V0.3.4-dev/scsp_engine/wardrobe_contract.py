"""Add scoped identities and association evidence to a V0.3 wardrobe export."""

import re
from collections import Counter, defaultdict


HAIR_PREFAB = re.compile(r"m_hair_(\d{2,})_(\d{3,})_(\d{5,})\.prefab", re.ASCII)


def model_key(model):
    return model["id"], model["file"]


def model_basename(model):
    return model["name"].rsplit("/", 1)[-1].lower()


def catalog_hair_models(index):
    families = defaultdict(list)
    for entry in index["entries"]:
        if entry["type"] != "prefab":
            continue
        match = HAIR_PREFAB.fullmatch(model_basename(entry))
        if match:
            owner, hair_model, _ = match.groups()
            families[owner, int(hair_model)].append(entry)
    return families


def hair_candidates(record, models):
    candidates = {}
    for role, entries in (
        ("exact_resource_definition", record.get("preferred_models", record["models"])),
        ("base_model_candidate", record["alternative_models"]),
        ("catalog_family_candidate", models),
    ):
        for model in entries:
            key = model_key(model)
            if key not in candidates:
                candidates[key] = {
                    **{field: model[field] for field in ("id", "name", "size", "type", "file")},
                    "role": role,
                }
            candidate = candidates[key]
            if candidate["name"] != model["name"] or candidate["size"] != model["size"]:
                raise ValueError(f"Conflicting model evidence for {key!r}")
            if model.get("label") is not None:
                if candidate.get("catalog_label", model["label"]) != model["label"]:
                    raise ValueError(f"Conflicting catalog labels for {key!r}")
                candidate["catalog_label"] = model["label"]
    return list(candidates.values())


def add_wardrobe_evidence(wardrobe, *, index=None):
    """Enrich legacy fields in place. An absent catalog keeps saved candidates only."""
    version = wardrobe["resource_version"]
    if index is not None and index["resource_version"] != version:
        raise ValueError("Wardrobe and catalog have different resource versions")
    families = catalog_hair_models(index) if index is not None else {}
    by_identity = {}
    owners = defaultdict(set)
    groups = defaultdict(set)
    for record in wardrobe["records"]:
        group, ident, owner = record["group"], str(record["id"]), record["character"]
        key = group, ident, owner
        if key in by_identity:
            raise ValueError(f"Duplicate wardrobe identity: {key!r}")
        record["identity"] = {"group": group, "id": ident, "character": owner}
        by_identity[key] = record
        owners[group, ident].add(owner)
        if ident.isascii() and ident.isdecimal():
            groups[ident].add(group)
        if group == "hair":
            hair_model = record["resource_definition"]["HairId"]
            record["hair_models"] = {
                "candidates": hair_candidates(record, families.get((owner, hair_model), ())),
                "official_default": None,
            }

    def link(group, ident, character):
        target = by_identity.get((group, str(ident), character))
        if target is not None:
            return {"status": "matched_same_character", "identity": target["identity"]}
        other_owners = sorted(owners.get((group, str(ident)), ()))
        if other_owners:
            return {"status": "owner_mismatch", "candidate_characters": other_owners}
        return {"status": "missing_record"}

    explicit_states = Counter()
    derived_states = Counter()
    set_identities = set()
    for outfit in wardrobe["sets"]:
        owner = outfit["character"]
        set_key = str(outfit["id"]), owner
        if set_key in set_identities:
            raise ValueError(f"Duplicate costume set identity: {set_key!r}")
        set_identities.add(set_key)
        outfit["identity"] = {"group": "costume_set", "id": set_key[0], "character": owner}
        slots = []
        for position, ident in enumerate(outfit["accessory_ids"]):
            resolution = link("accessory", ident, owner) if ident != 0 else {"status": "empty"}
            slots.append({"slot_index": position, "id": ident, **resolution})
            explicit_states[resolution["status"]] += 1

        hair_link = link("hair", outfit["hair_id"], owner)
        hair = by_identity.get(("hair", str(outfit["hair_id"]), owner))
        derived = []
        if hair is not None:
            for resource_id in dict.fromkeys(filter(None, hair["linked_resources"])):
                record_id = f"headwear-{owner}-{resource_id}"
                resolution = link("accessory", record_id, owner)
                target = by_identity.get(("accessory", record_id, owner))
                if target is not None and (
                    target.get("derived_from") != "hairstyle_headwear"
                    or target["resource"] != resource_id
                    or hair["id"] not in target["source_hair_ids"]
                ):
                    raise ValueError(f"Conflicting hairstyle provenance: {record_id!r}")
                derived.append({"resource_id": resource_id, **resolution})
                derived_states[resolution["status"]] += 1
        outfit["associations"] = {
            "dress": link("dress", outfit["dress_id"], owner),
            "hair": hair_link,
            "explicit_accessory_slots": slots,
            "hairstyle_derived_headwear": derived,
        }

    wardrobe["association_schema"] = {
        "version": 1,
        "identity_scope": "top-level resource_version",
        "record_key": ["group", "id", "character"],
        "explicit_slot_source": "CostumeSets.MstAccessoryIdList",
        "derived_headwear_source": "Hairstyles.HairAccessoryResourceIdListForClient",
        "hair_candidate_scope": "same_version_catalog" if index is not None else "archived_export",
    }
    return {
        "cross_group_numeric_ids": sum(len(values) > 1 for values in groups.values()),
        "group_ids_with_multiple_characters": sum(len(values) > 1 for values in owners.values()),
        "explicit_slots": dict(explicit_states),
        "derived_headwear_memberships": dict(derived_states),
        "hair_rows_with_multiple_candidates": sum(
            len(record["hair_models"]["candidates"]) > 1
            for record in wardrobe["records"]
            if record["group"] == "hair"
        ),
    }
