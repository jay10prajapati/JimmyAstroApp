# Classical Yoga Cancellations, Exceptions & Magnitude Checks

Original curated summary grounded in `vedic_toolkit/interpretation.py`, BPHS, Phaladeepika (ch. 6), and P. V. R. Narasimha Rao (PDF 108–132).

## Never Read a Yoga Name in Isolation
A yoga hit in a chart means its **geometric base condition is met**, not that a grand outcome is guaranteed. Always check:
1. Degree orb (close association is classically `<= 6°`)
2. Combustion, debilitation, and inimical compound sign relation (*Panchadha Maitri*)
3. Shadbala ratio (`>= 1.0` under the declared Raman/Sripati profile)
4. Functional nature for the rising sign (Table 30)
5. Whether the running dasha activates the yoga's participants.

## Raja Yoga Magnitude and Weakening Factors
Two planets forming a Kendra–Trikona Raja Yoga (by conjunction, mutual aspect, or Parivartana exchange) deliver much weaker or delayed results when:
- One or both planets are **combust**, **debilitated**, or in an **enemy/great-enemy** sign.
- Their degree separation within the sign exceeds **6°** (wide association).
- They receive close aspects or conjunctions from functional malefics.

## Kemadruma Yoga Exception
Base Kemadruma occurs when no classical planet (excluding Sun, Rahu, Ketu) occupies the 2nd or 12th sign from the Moon. Classical exception (**Kemadruma Bhanga**): if strong planets occupy a **Kendra (1, 4, 7, 10) from Lagna or Moon**, or Jupiter aspects the Moon, the isolation effect is substantially cushioned or turned into self-reliance.

## Gaja-Kesari Yoga Qualification
Base Gaja-Kesari requires Jupiter in a Kendra (1, 4, 7, 10) from the Moon. Its practical quality rises sharply when Jupiter is **unimpaired** (not debilitated, not combust, not in an enemy sign) and strong in Shadbala. An alternative lagna-quadrant check is retained in `yoga_review`.

## Neecha Bhanga (Debilitation Cancellation)
A debilitated planet should never be written off immediately. Classical cancellations include:
- The dispositor of the debilitation sign sits in a Kendra from Lagna or Moon.
- The planet that gets exalted in that same sign sits in a Kendra from Lagna or Moon.
- The debilitated planet is retrograde or receives strong aspect from its sign lord / natural benefic.
Even with cancellation, the theme often starts with extra friction or self-doubt before maturing into earned strength.

## Daridra Yoga Relief
Classical Daridra matches (e.g., lords of supportive houses joined with Dusthana lords) must be weighed alongside **trinal lord influence** (1, 5, or 9th lord joining or aspecting), Dhana yogas (2nd–11th links), and high SAV bindus (28+) in the 11th house.

## Pending Mercury Nature Tie
When Mercury has an **exact equal count** of natural benefic and natural malefic associations, classical rules leave its natural polarity unresolved (`pending_mercury_nature`). JimmyAstroApp retains **both** branches rather than picking an arbitrary winner and tags affected findings as `pending_tie`.

## Vipareeta Raja Yoga Qualification
Harsha (6th lord in 6/8/12), Sarala (8th lord in 6/8/12), and Vimala (12th lord in 6/8/12) turn adversity into delayed resilience — **only** when the planet is not debilitated and does not also own a Trikona (1, 5, 9), whose own house suffers from Dusthana placement.
