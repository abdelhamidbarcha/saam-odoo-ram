from . import models


def post_init_hook(env):
    """Ne préclasser que les articles identifiés du jeu de données pédagogique."""
    kinds = {1: "other", 2: "other", 3: "other", 4: "other", 5: "ram",
             8: "pc", 9: "pc", 11: "assembly"}
    for num, kind in kinds.items():
        item = env.ref(f"saam_donnees.article_{num}", raise_if_not_found=False)
        if item and item._name == "product.template" and item.exists():
            if not env["saam.ram.part"].search_count([("template_id", "=", item.id)]):
                env["saam.ram.part"].create({
                    "template_id": item.id,
                    "kind": kind,
                    "capacity": 8 if kind == "ram" else 0,
                })
