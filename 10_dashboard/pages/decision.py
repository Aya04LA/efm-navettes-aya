"""Page Decision (Aya) : creneau recommande et comparaison des modeles."""
import altair as alt
import pandas as pd
import streamlit as st

from commun.acces import base
from commun.config import BLEU, HEURES_CLASSEES, MIN_TRAJETS, ORANGE, PERIODE
from recommander import FACTEUR, candidats

pc = lambda x: f"{100 * x:.1f} %".replace(".", ",")
retenus, taux_global = candidats()

st.title("Où ajouter un départ ?")
if not retenus:
    st.warning("Aucun créneau ne remplit les critères.")
    st.stop()

p = retenus[0]
st.success(f"**Essayer un départ de plus sur la ligne {p['ligne_id']}, entre {p['heure']} h et {p['heure'] + 1} h.**", icon=":material/add_circle:")
a, b, c, d = st.columns(4)
a.metric("Trajets en retard", f"{p['nb_retards']} sur {p['nb_trajets']}", help=f"Période : {PERIODE}")
b.metric("Taux de retard", pc(p["taux_retard"]), f"{p['taux_retard'] / taux_global:.1f} fois la moyenne".replace(".", ","), delta_color="off", delta_arrow="off")
c.metric("Risque prédit, forêt", pc(p["risques"].get("foret_aleatoire", 0)))
d.metric("Risque prédit, boosting", pc(p["risques"].get("gradient_boosting", 0)))
st.markdown(f"Sur ces {p['nb_trajets']} trajets, {p['nb_departs_tardifs']} sont **partis** avec au moins 10 minutes de retard : "
            "leur retard existait donc déjà au premier arrêt.")

jours = sorted(p["par_jour"], key=lambda j: j["nb_retards"] / j["nb_trajets"], reverse=True)[:2]
st.markdown("Jours les plus touchés : " + ", ".join(f"{j['nom']} ({j['nb_retards']} retards sur {j['nb_trajets']} trajets)" for j in jours) + ".")

st.subheader("Les dix créneaux qui remplissent les critères")
df = pd.DataFrame([{"Créneau": f"{r['ligne_id']} à {r['heure']} h", "En retard": r["nb_retards"], "Trajets": r["nb_trajets"],
                    "Taux": r["taux_retard"], "Risque forêt": r["risques"].get("foret_aleatoire"),
                    "Risque boosting": r["risques"].get("gradient_boosting")} for r in retenus])
df["Choix"] = ["Recommandé"] + ["Autre candidat"] * (len(df) - 1)
g = alt.Chart(df).encode(y=alt.Y("Créneau:N", sort=None, title=None), x=alt.X("En retard:Q", title="Trajets en retard"))
barres = g.mark_bar(cornerRadiusEnd=4, size=20).encode(
    color=alt.Color("Choix:N", sort=None, scale=alt.Scale(domain=["Recommandé", "Autre candidat"], range=[ORANGE, BLEU]), legend=alt.Legend(orient="top", title=None)),
    tooltip=["Créneau", "En retard", "Trajets", alt.Tooltip("Taux", format=".1%"), alt.Tooltip("Risque forêt", format=".1%"), alt.Tooltip("Risque boosting", format=".1%")])
st.altair_chart((barres + g.mark_text(align="left", dx=5, color="#333333").encode(text="En retard:Q")).properties(height=360), width="stretch")
pourcent = st.column_config.NumberColumn(format="percent")
with st.expander("Voir les valeurs"):
    st.dataframe(df.drop(columns="Choix"), hide_index=True, column_config={c: pourcent for c in ("Taux", "Risque forêt", "Risque boosting")})
st.caption(f"Critères : {MIN_TRAJETS} trajets au moins, départ entre {HEURES_CLASSEES[0]} h et {HEURES_CLASSEES[1]} h, taux et risque prédit au moins "
           f"{FACTEUR} fois supérieurs à la moyenne. Les créneaux sont ensuite classés par nombre de retards.")

st.subheader("Les modèles font-ils mieux que la référence ?")
noms = {"reference": "Référence (taux passé du créneau)", "foret_aleatoire": "Forêt aléatoire (Kaoutar)", "gradient_boosting": "Gradient boosting (Aya)"}
m = {x["_id"]: x["mesures"] for x in base().modeles.find()}
st.dataframe(pd.DataFrame([{"Modèle": noms[n], "Précision": m[n]["precision"], "Rappel": m[n]["rappel"], "F1": m[n]["f1"], "PR-AUC": m[n]["pr_auc"]} for n in noms if n in m]),
             hide_index=True, column_config={c: st.column_config.NumberColumn(format="%.3f") for c in ("Précision", "Rappel", "F1", "PR-AUC")})
st.caption("Test du 23 au 30 avril 2024, sur des trajets que les modèles n'ont jamais vus.")
st.info("Cette analyse montre où sont les retards. Elle ne prouve pas qu'un départ de plus les réduira : il faut mener un essai et comparer avant et après. "
        "Certaines lignes, dont la 28, sont gérées à la fréquence : la MBTA conseille alors de juger l'intervalle entre deux bus plutôt que l'horaire. "
        "Les chiffres décrivent des bus de Boston ; le campus doit relancer la chaîne sur ses propres horaires.")
