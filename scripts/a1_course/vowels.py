"""What a recording really says, sound by sound.

A speech recogniser writes the likely word, so “дим” passes even when its vowel is nearly “і”. Here a model that knows
letters and no words compares the recording with the word and with every spelling that is one sound away from it. For
“и” and “і” the vowel is also measured, and judged against the “і” of the same speaker.

The facts go into the receipt of the lesson. The rules (``judge``, ``judge_pair``) run on them in CI, without a model.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import math
import re
import statistics
import sys
from collections.abc import Iterable, Iterator
from html import escape
from pathlib import Path
from typing import Any

from scripts.a1_course import measured

ACUTE = "\u0301"
VOWELS = "аеиіоуяюєї"
RATE = 16_000
# Letters only, without a language model; Apache 2.0, trained on Common Voice. It runs without a graphics card.
MODEL, REVISION = "Yehor/w2v-xls-r-uk", "e3ced4def0d70be3aab0f2db598a59961fe9ab3b"
# The same kind of model, which also writes “+” before the stressed vowel; Apache 2.0.
STRESS_MODEL, STRESS_REVISION = "mouseyy/uk_wav2vec2_with_stress_mark", "f3cb18b03acfeb9f8311961cd9f4af329d996158"
QUIET = 0.2  # seconds of silence put around the recording
STEP = 0.02  # seconds from one answer of the model to the next

# What a learner must not hear for a letter. “і” for “и” is also what a soft consonant before “и” sounds like.
NEAR = {"и": "іе", "і": "и", "е": "иє", "о": "а", "а": "о", "г": "ґх", "ґ": "г"}
VOICELESS = "кпстфхцчшщ"
VOICED = {a: b for pair in ("бп", "дт", "зс", "жш") for a, b in (tuple(pair), tuple(pair[::-1]))}  # “гриб”, “грип”
WEAK = {"и": "е", "е": "и"}  # these two come close to each other in every unstressed syllable; that is correct
SOFT = "дтзсцлн"  # a “ь” makes another sound of these: “рис”, “рись”

# The limits were set on recordings with known words; the numbers are in `plans/a1-course/README.md`.
WRONG, UNSURE = 4.0, 0.0  # another spelling explains the recording exp(4) times better
OTHER_WORD, ODD = 3.0, 0.7  # the same for quite another word, for each letter
OTHER_STRESS = 2.0  # the same for the word with its stress on another vowel; never sure enough to stop a lesson
SAME, CLOSE = 0.6, 1.0  # Bark: “и” within the speaker's own “і”, and so near that a learner may take it for “і”
# The middle of the stressed “і” of the people whose recordings the course uses: 28, 44, 8, 4, 8 and 4 words. Then the
# three Google voices measured in lessons 10 to 14: 24, 18 and 16 words. Gacrux and Sulafat: 13 and 6 stressed і
# in individual lines recorded on 28 December 2026.
Centre = tuple[float, float]
VOICES = {
    "halia": (3.02, 15.02),
    "anna": (3.36, 14.64),
    "zhenia": (2.64, 13.26),
    "tohaomg": (2.78, 13.50),
    "Bicolino34": (3.06, 14.48),
    "UnconcernedCape": (3.04, 14.08),
    "computer-Leda": (2.96, 15.78),
    "computer-Zephyr": (3.51, 15.83),
    "computer-Puck": (2.92, 15.08),
    "computer-Gacrux": (3.21, 15.26),
    "computer-Sulafat": (3.60, 15.49),
}
# Keep the older readings too. The new takes (49 and 13 stressed і) place Puck more than a Bark from his old і.
CONVERSATION_VOICES = {"computer-Leda": (3.29, 15.43), "computer-Puck": (3.03, 14.03)}
FAST, REST = 40, 150  # ms: the last sound ends as fast as a cut one; the quiet room after it that shows it is whole
ENOUGH = 3  # words with a stressed “і” that tell how another speaker says it
MEASURE = "python -m scripts.a1_course.vowels LIST.tsv --centres"  # prints the line of a new voice for VOICES
# Recordings that are right although the stress model hears another stress: SHA-256 of the file, the word as printed, the
# word as heard. A new cut of the same recording is another file and needs its own line. The proof of each stands in the
# table “Recordings the stress model mishears” of `plans/a1-course/README.md`.
MISHEARD = {
    "e4aff973c3c9b695f5e205d26fc39c6c655629a6d9404c4ca8e7f6e00ab1ae3b": ("дя́кую", "дяку́ю"),
    "937cf731e43d1587e8d2047869899110c61f32b431ed65752f5d406ddbeb05a1": ("дя́кую", "дяку́ю"),
    "6ade1bd0acae85e2a7a570b0f43b453f08734b040168ed5ab1333100be210a08": ("дя́кую", "дяку́ю"),
    "976c5e41883ccbdc7a26651d1cd3092a9a844ae7dad4b1242a4fa66c0bef6808": ("дя́кую", "дяку́ю"),
    "f59b168a8ac55707cfb3441431ed21797796cf3e5dc5f80259ca1e00d6902636": ("дя́кую", "дяку́ю"),
    "98687dea7b15dca4a0988d239e1850f043f472f092d0d1659792ef32919ee671": ("дя́кую", "дяку́ю"),
    "35bac9190e2ff6545ea93cb3c10fa470a0dfeafe8130c0829dd35be831fffbfe": ("яка́", "я́ка"),
    "64804dc0b0b07944e9df2130711a57d599a6da36c74d5fcb5f76334191fc66c5": ("яка́", "я́ка"),
    "233c983cfd6bf0868f720c9bd65ee643ca81a6403d78b775930ade1636e485a0": ("зо́шит", "зоши́т"),
    "59130733e7f655f98fb1c76aebf22e9e51e20e0d5ac28af757f795a4d1fa44c0": ("зо́шит", "зоши́т"),
    "fd971241a8c9caa6324cb28d1282520c511e682cde85a845c4c0d2bdb32feada": ("сім'я́", "сі́м'я"),
    "1efc67153af0b86ad5ddd07d762f8225faa10135c211a55274e526f7349488e2": ("те́бе", "тебе́"),
    "c39df689610168c1b69ad2ff07edb8c412130043968a9a2900f3a0dbaff537f8": ("те́бе", "тебе́"),
    "36277912a27c63db4741df1ad6cc961e6ecccae8cdc7a8dc8c2d2f3fc7bf35f7": ("те́бе", "тебе́"),
    "dc3719180aa5036df2469d97a9b6aafebf7d16f4fe668306b71c85b5e22c1341": ("те́бе", "тебе́"),
    "9f1ac95ae43996c828a59cbc640f3a4511d0ffe908b6b4267e9f3c9f18511a0a": ("те́бе", "тебе́"),
    "9f8651131494c4a55c4767819f4427d9986e936e058983fb74d1d0bdf75f415f": ("те́бе", "тебе́"),
    "8588a8a95428b5d6acb3e54c127cacde104d545b862dedb37e22028bed03b6a5": ("те́бе", "тебе́"),
    "b3122774768065c1e87886617be8c41cca60a08deca286fabfcd24579139cbf4": ("те́бе", "тебе́"),
    "e15baeebe63e1ae869c8d4dc6d19e37251bb0a72ec3665c3d9769c34a7d35462": ("ме́не", "мене́"),
    "a79aa582dcfad7da49d4bdc2e3dffac40b16b822055d64f8ff2c301af155809a": ("ме́не", "мене́"),
    "205abbe411cd93f1bfa8027e937ee26696c3f18637b8d2a5b68d8890da16dee9": ("ме́не", "мене́"),
    "8e1c2366f79664b2c04c7f1c0ce884555e6b7bce9815d302684295b48b12c631": ("ме́не", "мене́"),
    "83b169cdba7b574f14e2bb1d5c59e8d282617a74dc2980e35f5266aef28dd77a": ("ме́не", "мене́"),
    "76f312b36c05dc3857553762b98251277f616120f6d9a22c37fecd396f0147a6": ("де́в'ять", "дев'я́ть"),
    "f7e48932f6c15d6150c804aa21193095faed755a475106e961e6866f3928d2cb": ("де́в'ять", "дев'я́ть"),
    "109c05259a39a692c4f920c1dd972f914fc84ed74419f7d9406e0afb02fcc613": ("йому́", "йо́му"),
    "b252d6cb76b1a1995f245f6bb4d06ff43ed51244e31f4008d70b1223502c48b4": ("дя́кую", "дяку́ю"),
    "778a38e312f4b921ae8e20cf66e30570081c8a04fdbf5e3e827823ea6501f165": ("дя́кую", "дяку́ю"),
    "7796c4721ca2cc0abda691d0a9465a7ee401de1252f0061abec0a550f21d049f": ("дя́кую", "дяку́ю"),
    "3005f18d0feb62aa908a764d7ce6bca25bd62c94dbf55b2d703df073ad36115f": ("дя́кую", "дяку́ю"),
    "bbf80fc543061e9c4c1c96a4134b64a12ac0a9d70bf537b7ee6f9502421106a6": ("дя́кую", "дяку́ю"),
    "bc5bc87372246aec3456fa3c31c6f846b948c3b34ca881cbe87efda210833096": ("ки́їв", "киї́в"),
    "eca8b149c7ab88026a5462034b62dd6673536d58c13acbca411fd72461b3966f": ("добра́ніч", "до́браніч"),
    "06b71be9723a7b09d0ebcf9f0bc3a401c041cc77ce981adc0744f972493eb983": ("добра́ніч", "до́браніч"),
    "33c2b84ab27ffd33284c330b6452dfc937254e0be46547ef91acb6d4dfd75e89": ("добра́ніч", "до́браніч"),
    "fb04b592ca31620318ec1bdbf7ef4205b4ec4e324de3930f424f5209561d725a": ("дя́кую", "дяку́ю"),
    "bba3b6b068a33c77f3560a7b3249ffccc5b6965ce358422d4a5448d481fc1e88": ("дя́кую", "дяку́ю"),
    "02fa9d192ebefb642805fe6d851d032a26d7d8dcde430af1228b8170f79d9ec7": ("ки́їв", "киї́в"),
    "f3054dffed7cc7ef7ceacafa3d47dab3cb5bcb19bccd7c2bc20024df532a64fc": ("дя́кую", "дяку́ю"),
    "851941cc9903a4cc0a1938d4fae40b3dd6a4e9343d970d3f1c8066113893c87c": ("зо́шит", "зоши́т"),
    "36745219e0c202e6a305515b807d23ec5e02a22e6627d5175d68d6dcd899d169": ("зо́шит", "зоши́т"),
    "f6a129da3c3ca273a9863ab8a2c9b68f8a40a00cd7bcff61eec4b1863f65f1b0": ("зо́шит", "зоши́т"),
    "460280e78a73198f4deba64d618868561cf883cb7fbadadc166d5214dc6a20a0": ("дя́кую", "дяку́ю"),
    "41bcfe9d6aa61a707455566e64e32048102d720ff78b6b9b6de3ff62d7daf439": ("дя́кую", "дяку́ю"),
    # Lesson 7, thanks-open.mp3: first vowel −14.3 dB, 308 Hz, 240 ms; second −18.4 dB, 174 Hz, 160 ms.
    "11bf68d069acebceed49297f6f4fb808017ae453a972fcc036e8ab565f202bb4": ("дя́кую", "дяку́ю"),
    "ec7831af34fe10d80fa2d76884d9c8711e1b48f16ce49c117fb51df4e3b44dc3": ("дя́кую", "дяку́ю"),
    "67e85e89596c728ec7cedfe471165e17e5cf789521efeeb7750799911dda14e9": ("дя́кую", "дяку́ю"),
    "932050249fb77af1c4757f601c3e8301311185de497f526aad4b992b7ff04a46": ("ки́їв", "киї́в"),
    "b50ea2f11e96f7de36b33ecef7aac739da82a5351192c4ac55aa70eb09472725": ("дя́кую", "дяку́ю"),
    "4e291fc231747d596924a63d363d1eef8e01dca02960e23324ea536e7e507d83": ("дя́кую", "дяку́ю"),
    "27857d50e82218d0e728dc6e8ee51fd84aa72bec2c92eacdf717918d08a07922": ("дмитро́", "дми́тро"),
    "487005f96465f79c4bdc71915d799b0c0d0777b5d659466f54d7e504f89c8a0d": ("дмитро́", "дми́тро"),
    "b9c346e17ce3e77daeb8f7adae39039e66bc0a1fa9866ffeea8464e30e703ec2": ("дмитро́", "дми́тро"),
    "043219986a67472611b3bb450fee15add8f21152e78b3b311158839b4beba341": ("дмитро́", "дми́тро"),
    "3784ec150ca3628ab280508bf24aadf899b8df6b1a651c2d1a2955a78f194a43": ("павло́", "па́вло"),
    "a5b6b8e777e0061d89ebc32147221552d13846b69e488f560f374012b2e65caa": ("дя́кую", "дяку́ю"),
    "b5db7bdde879ac03110e119e23c530e7c4255e4c4eda7b863d7014135cb836fd": ("дя́кую", "дяку́ю"),
    "7a6d04e2dbc9c86d81aa7ad848938d2c272993c6e73b2fc7854e977eaf19fa6c": ("дя́кувати", "дякува́ти"),
    "979df41e9b40895b6e9e350c1a545d84caf3005ffc08763de1fa5e4c310c8972": ("дя́кую", "дяку́ю"),
    "ad821288c6ef372878d61dcb590dcb298cb1e46cf7a8d6ba87144cbe972e922e": ("дя́кую", "дяку́ю"),
    "81d39c7f1a08c2bcf905ab304e26aa74010fc4c1b693c19f6c28da733dd840e4": ("повторі́ть", "повто́ріть"),
    "9127cbd7df522c74d0cb7d7f1c3b240cbe1827d89ecd3df1f4fedb66620c6dee": ("живу́", "жи́ву"),
    "7e210d7d881fca59855b9d5431ad797b83ebc9fd7f055678a6d87f3fd430f25c": ("дя́кую", "дяку́ю"),
    "34e83cc20634a9d8b0c10e18b3c3f8ec6b75267899d9477f2dc18d957afd1f65": ("дя́кую", "дяку́ю"),
    "8b0e926d9b91290d9d551c4be0a4b6d0eeb383b601e691769e811f444a0c5533": ("дя́кую", "дяку́ю"),
    "f824aef5e5f9477be8710e598fc52bbca5f239942851929c3ffea30806c8df04": ("дя́кую", "дяку́ю"),
    "7c8c6d1bcdbc9d0441d38f30c08fc3a1d473bb05c9422fdf56390ecd6baba346": ("дя́кую", "дяку́ю"),
    "46608b617e61b4f75bec4c656d850b9b0cd097435a8dbd0e1bd916e900da1587": ("дя́кую", "дяку́ю"),
    "b5e65092bfa5afc7e96434b09a0dd5b1b7c3353dd6a9719d9e6586b7a53610de": ("до́брий", "добри́й"),
    "f099c84ee9cf696de0b80a798951fa4889f667df23442669fe994a90f9f35575": ("добра́ніч", "добрані́ч"),
    "e6d9f9a3d04cde04a9ec6ab63bb1494270d15de2b71a543d47fd08ec614ed948": ("дя́кую", "дяку́ю"),
    "cecbf0a76558d8904ade6b31f4fd39bb1c8cdf25699c5b55f0b64bfc41482787": ("дя́кую", "дяку́ю"),
    "a1d3613b87a4b84b2e110888750f13e3523e293d70a87de1316a2b1397225571": ("ки́їв", "киї́в"),
    "bf06315d9fb51be12210ec274eb20cb8133e530498fc511a42fcf591036ecb5c": ("дя́кую", "дяку́ю"),
    "1d76559c3c85b987c25b52af789846cdfc81d2a555a4753a4a915dc837ef1f79": ("оле́на", "о́лена"),
    "9cf86026c86d7cf16159db8865762def03bee743db3863d668766a8fa5ac8b6a": ("добра́ніч", "добрані́ч"),
    "20c33ca435665b0a67bdf99a3220f28f9816faabe4fd9585177849bd47f01826": ("ні́на", "ніна́"),
    "d23bbeebc3f8ad3e8d755363397438cd464a97e5b8eaf8ab5e0f75629fb60a69": ("дя́кую", "дяку́ю"),
    "22d34860664f67afc04f352b4b18e3fe91c65ff604eedf686e136fb8cb701299": ("дя́кую", "дяку́ю"),
    "cd1e4abbe95d2d349db3b1fc0195825d207bffa54e33873a9305fae21231eeb7": ("оле́на", "о́лена"),
    "752b187010ff65bd69bf29f0c1a4bc5c6e8e5ef73b193af66d28839b895d5ae1": ("дя́кую", "дяку́ю"),
    "dcfcd01efd711187fc20ec6f434eecb62ce6b3fc46aa1f5ebcc230baf43575ae": ("добра́ніч", "до́браніч"),
    "e2ded787f784ed5e5edc3dd2b80532d4be0620c6312b42bbe37ceb41b0a1aedf": ("добра́ніч", "добрані́ч"),
    "bde9894fb4461eec444539f4aa665c158a35487e18faf94f0ea7f47117127e59": ("ки́їв", "киї́в"),
    "b2b609096d64dbdce2bd57ef8c346e2aae58e8232169bfe80163153ea564d863": ("ки́їв", "киї́в"),
    "3b217cbd75e44a0ce515f69f9c750499c01559c8acbea579611677bc510d5d3d": ("дя́кую", "дяку́ю"),
    "93a0b724e96299b5fec095622a4e44a0bcef36644f2d83589cb9298868bb239d": ("дя́кую", "дяку́ю"),
    "5d3163b56720db8657a4d3f490e10fc95bab34f5b7b61d6426d669689f608bd2": ("дя́кую", "дяку́ю"),
    "f7d2098a970ed408f24ce61a37bedd47ff2a0ff9e0fc22cfe1b171b36e77ec0f": ("дя́кую", "дяку́ю"),
    "6051e01077d13b3a683b0a434de810516957ecb270e171e5657b8d97a817b705": ("дя́кую", "дяку́ю"),
    "c8b355e2227e4e5932c34c8fa559daebfec4b96a55cfa9a59cef510592b5eed2": ("ні́на", "ніна́"),
    "bb9d90952b87780af3c01f2eac4fff5a4e8d6c3eed3ab6f74c8567895eefb0e7": ("дя́кую", "дяку́ю"),
    "5226d96c10e1278e1c77bc1e3e4179ac5b8be07831b78774bdc589b5f16bcdf9": ("дя́кую", "дяку́ю"),
    "4b67e5ae504ca0fca19bcf1e212fc7f5cccba912b9e158f790dcda2cc1089113": ("ім'я́", "і́м'я"),
    "0717c6f2c1141c24f61255cd24aff37c73fff6487d2c70e1f9fa2f5bdc2cbd6d": ("оле́на", "о́лена"),
    "db9750a31f29130d4e523cd7105534c8a9bbf2d1034d04ac9ad40d185ce67de3": ("оле́на", "о́лена"),
    "568840c72433c296a4fe1803f4d4d9abae72fc50c2e0aacd1e6b1522f8d5f3f8": ("дя́кую", "дяку́ю"),
    "264965679fc2edc471558f42a94858fbf07cf4a617b98f78caf555b8155b7496": ("дя́кую", "дяку́ю"),
    "b763f5dcc4aac8866d3d80ca86ea3d13e265beb9219ca21d914799f8de4fe3a1": ("дя́кую", "дяку́ю"),
    "6d4a143412815105efe60c2203bb8e5cb6ed9e8588621e9d7d86add092d7484e": ("дя́кую", "дяку́ю"),
    "b4bb7f8e88e0c6c7b2fb8ee9386e7f46de22823e3f6459205880f6d7f94c810f": ("дя́кую", "дяку́ю"),
    "93e549dc083c5986604ca0b3e9432752650decdb7620b8ff9e3be5a4bf2ad712": ("добра́ніч", "до́браніч"),
    "6d61fe90d5590f19a8aeef1e0980177df3a487d485afe0806569318ad0a3e331": ("добра́ніч", "добрані́ч"),
    "61ff32d89b028fd8923e3238952ea130f8f8c440800075ec96befb9d1da3f0e6": ("добра́ніч", "добрані́ч"),
    "92ac5672099c0d844b2e10f094752c936f6ebe4e683b4a32240803c092bdccb5": ("дя́кую", "дяку́ю"),
    "780e57f4b4a0f2455f54e5b00cd3eb2475736c7461943ea0185e9f6eb0aa07b5": ("дя́кую", "дяку́ю"),
    "963d2632ad86a15aa6fc6e8aa06c445755e1f4cb19b7c9ea136b0d301cf42d1e": ("дя́кую", "дяку́ю"),
    "1ba763bfb58c8c01f6193e0488fe7130ec60f1e968390ddb7ed8da0f1956decb": ("дя́кую", "дяку́ю"),
    "d595e6540ca3bf2862c5128ddc1acbaf449eecbceb06ba7c37239c35e95584d6": ("дя́кую", "дяку́ю"),
    "0697bbcac685bec175d1413b1d920aa46b77d468cb3dc8957c61560ca2308b2a": ("дя́кую", "дяку́ю"),
    "103d3266a0da63d3955db068099eefd0aef616c4a159c7fcd45f4629fa2d9899": ("дя́кую", "дяку́ю"),
    "7888d35f3f6b016d6df632b5be75a44c6b3842ea200a41924fbc0430c7343dee": ("добра́ніч", "добрані́ч"),
    "802c4da4e641cb2b53a404640e320771c131321854a63b4ca7deb13cf30c654c": ("ки́їв", "киї́в"),
    "21bf3a3893cc41f2f86341cfc1db2af36811a5293fe670ef3654b847c3fb3404": ("ки́їв", "киї́в"),
    "bada96635a30df5f2d2799e6ca003edfdfeaf3ac5651f3231fcdc807c00ccc52": ("ім'я́", "і́м'я"),
    "cda5ac692921149ccaa6ba8b4f1583cb7459af303af3b2740ce799f621dd46e8": ("дя́кую", "дяку́ю"),
    "1ecf96435d3eae1c3bd7735c70b8fe6d47549110fb10ad0366369d5237163aa5": ("дя́кую", "дяку́ю"),
    "e64e798ded6eb086bacbf97e88398ff82189277e45badf6b50828ac87a0f9939": ("дя́кую", "дяку́ю"),
    "3acb7daedf48b4680d683e3bf05b88ce9ff2d3096a22cf39f9f7ad29f2582c62": ("дя́кую", "дяку́ю"),
    "9f8b776b105f786c6aebb629c227f47c689216b1a4ae7b40978cc8a9b7f847fe": ("ки́їв", "киї́в"),
    "e763a560ad88f70ec6930344ae87f160c2b29d511da656fc1e46eaf90782f341": ("ки́їв", "киї́в"),
}
# A second stress that the model mishears in a recording of the table above, with its own row in the same README table.
MISHEARD_ALSO = {
    ("b4bb7f8e88e0c6c7b2fb8ee9386e7f46de22823e3f6459205880f6d7f94c810f", "живете́", "живе́те"),
    ("3acb7daedf48b4680d683e3bf05b88ce9ff2d3096a22cf39f9f7ad29f2582c62", "ки́їв", "киї́в"),
}
# Recordings that are right although the letter model hears another sound in them: SHA-256 of the file, all its words
# as printed, the same as heard. The proof of each stands in the table “Recordings the letter model mishears” there.
MISHEARD_SOUND = {
    "178c8f0d6f3bbe0b708f91c2f944f12b8341ebce9b3d3f5a033b328c8ec461d0": ("чи це мій зошит", "чи це мій зошид"),
    "80c89afe01932a2694027cf27186e221548a81b4d301e3ba3c49064972164f97": ("ні це не зошит", "ні це не зошид"),
    "851941cc9903a4cc0a1938d4fae40b3dd6a4e9343d970d3f1c8066113893c87c": ("це зошит", "це зошид"),
    "5cf2eaba886bda9b786a03b9dc55d24e07c71d757425ef11060612c06d99c129": ("де зошит", "де зошид"),
    "70d24c3aebbe68a5d39f45a39e5a0ba6d8a11f56ae77b6939a4139dd80acff12": ("де фото", "де фота"),
    "bda53eec8555121018e898a990d46293162479ba956d1d74169f3507342a3db9": ("привіт", "прівіт"),
    "64b4cedc53898adebe7b31e3f6739e34e01d933adf4d3a0a495d346c6e32325e": ("як вас звати", "і як вас звати"),
    "1162cc20c9d687e0bbc5e35edfa929c147009a9899a2933ff9fb4c13427538f7": ("ольга", "ойь га"),
    "396c1eb7f35b30684170b7839c8b60bc158a0971689baddfa866f3b230f14b2c": ("театр", "тиатр"),
    "3e5d03e8b8f46614e9a3a698172d6d0d5995cc7788a652c64cab540d5a7469cb": ("е", "ее"),
    "01e4c4ab1f4884cdfcc6a33efcc4af35cd5eda3ff794d4b6420f8297a9cd459e": ("і", "іі"),
    "50ce9dc43a04ffb2d2a1bb63939747e9e6e93a308719020f3bf63c293f0b61b6": ("о", "е"),
    "95512a3f2b3c345f04eadfa5acd37cfe870bb08fec55699421ebf3b209f7a1b5": ("у", "уну"),
    "752b187010ff65bd69bf29f0c1a4bc5c6e8e5ef73b193af66d28839b895d5ae1": (
        "привіт привіт сік так будь ласка дякую будь ласка",
        "привід привіт сік так будь ласка дякую будь ласка",
    ),
    "28dbb40b605ac0a48f48b9baacfc279c6cf2b0590c44f1d212db78d709ae57d6": ("привіт", "привід"),
    "f85d178c55c4d5deb6393544b5e123eb0fcf7d33b692d612ede20e7d8266741f": ("привіт", "привід"),
    "b7e313960ba3a7ed3a1e3f7520a212475086c12283e2d9b12cff639c87781a4d": ("мама тут а тато там", "мама тут а тата там"),
    "ff4777adcaae4a0f9e91c33df684c66e64f4e9325396ce1110824581869ecdf4": ("привіт", "привід"),
    "8f96fa4859f0ce6de134163cadee0d42586895951b35e84ff76896f70d0cc4e5": ("дуже приємно", "дуже приємна"),
    "3903a76b0d34923389a487d547bde2f29080af58603c6d8b64f75d69dd8629b1": ("дуже приємно", "дуже приємна"),
    "46bc19d38511c9ffe26ae7ed80516ff768fe18fb3ec902d50c91303f621db579": ("и", ""),
    "b0549ecfc50539fb3ce84e6b5dcc6831ca48f3d784796fff94f3716c04e592e7": ("привіт ти де", "привід ти де"),
    "dcfcd01efd711187fc20ec6f434eecb62ce6b3fc46aa1f5ebcc230baf43575ae": ("добраніч", "добреенч"),
    "80be86e24c6ea263ced7f5e322b864a04833eb1dfd435877f6d9d649030c58b4": ("це кафе", "це каф"),
    "c6d4ac153741f3f17b166070caf4cf24ce72e2de983c897acbb75a941409c880": ("кафе", "каф"),
    "4e3e901f109323ea8f6655a6582adda115e84040514bb771f04772b7b3a9b2a5": ("а де кіт", "а де кід"),
    "e5b1a29572f5a2e5502e981db502a84551000f268fc29528e75309b1d8a28e9c": ("що це", "о це"),
    "bd445358c447386148d0429fdd1fcc46e738dc2c8a9b4400074b7dd42599f438": ("дуже приємно", "дуже приємна"),
    "17cc02c5a06674201e33b15b8a681b88cc73dd835305ca9ada914f928efd3f46": (
        "моє прізвище коваленко",
        "моє прізвище коваленка",
    ),
    "4561592abf0d0986d6b29e57b14e0a87b06d14ecee3885136482cde2c8bdab49": ("привіт", "привід"),
    "a38540e459efb382704a909afb95feae3f7d2ac3ff683b443ad4678804caf486": (
        "це мама а це тато мама тут а тато там",
        "це мама а це тато мама тут а тата там",
    ),
    "78d801fa28811b6b9b0eec383a54cc2469173b6a32f692fb2cc6ecf3ea467375": (
        "що це це борщ а хто це це я де телефон тут",
        "що це це борщ а хто це ци я де телефон тут",
    ),
    "b2b609096d64dbdce2bd57ef8c346e2aae58e8232169bfe80163153ea564d863": ("моє місто київ", "моє міста київ"),
    "3b217cbd75e44a0ce515f69f9c750499c01559c8acbea579611677bc510d5d3d": (
        "привіт як справи добре дякую а ти як добре",
        "привід як справи добре дякую а ти як добре",
    ),
    "f9954db28b855cc7b0efdd8547372de38be9684b166d46f5e5c9bda97186b833": ("ні це не кіт це сік", "ні це не кід це сік"),
    "6051e01077d13b3a683b0a434de810516957ecb270e171e5657b8d97a817b705": (
        "привіт як справи привіт нормально дякую а ти як добре бувай бувай",
        "привіт як справи привід нормально дякую а ти як добре бувай бувай",
    ),
    "83f9493f997d25ece9e87fa8d1ec4f6105013f5558bd5b81aedaccb9a13cd33e": (
        "дуже приємно я дуже радий",
        "дуже приємна я дуже радий",
    ),
    "37536e6d39609949d87448dddd5298ab5a58f1b01d9538dbd3031ca4c63c47f6": (
        "привіт добре а ти як",
        "привід добре а ти як",
    ),
    "5226d96c10e1278e1c77bc1e3e4179ac5b8be07831b78774bdc589b5f16bcdf9": (
        "привіт як справи привіт добре а ти як добре а де віра вона там де банк дякую",
        "привід як справи привіт добре а ти як добре а де віра вона там де банк дякую",
    ),
    "f2c93b7377028deef58922e1cdff8462f0da7c2ccd4a21f779b274b303eaad90": ("це павло", "це павла"),
    "3dd60f89d68470dfce4c01f083ac818f7186a1164ce9b3bc5ac23b5ab480e87d": ("дуже приємно", "дуже приємна"),
    "2e724f0c78030194e76dd5263cbc55d5becb4bdc5f23b1ffa037faca8c7f32e2": ("де ви живете", "де ви живети"),
    "6444732d03b3a74d58412f65a3d6b4c84621736118256f6627044b5b431a2fe8": ("кафе відчинено", "кафе відчинена"),
    "0506d2e78fb9696f0dea587c87b6607e984b2dd4e488ce871172d83eb0c9cbb2": (
        "хто це це моя мама а це це мій тато а де ти ось я а це мій кіт",
        "хто це це моя мама а це це мій тато а де ти ось я а це мій кід",
    ),
    "a0505b980cb5c76e724e90edc46d7fbf7986e90f2bba598f382011a309ec1799": ("привіт", "привід"),
    "145cc0d2383adda1b1f5e758175a309ac3306cee5f0194594809ddae0977e492": (
        "хто там це віра привіт привіт як тебе звати мене звати ніна дуже приємно",
        "хто там це віра привід привіт як тебе звати мене звати ніна дуже приємно",
    ),
    "928cb4f63fe4aad6e438bc1d5a6fe90d2e475fe2c7a761b814d0177859c8ad62": ("це борщ", "це боршть"),
    "949388e67c709aba094c33de1521d62e38fb8b8c3ef4dfd3a23d37fe62e30513": ("це борщ", "це борть"),
    "3acb7daedf48b4680d683e3bf05b88ce9ff2d3096a22cf39f9f7ad29f2582c62": (
        "добрий день мене звати марія як вас звати добрий день повторіть будь ласка мене звати ніна дуже приємно це київ так це київ а хто це це моя мама дякую до побачення до побачення",
        "добрий день мене звати марія як вас звати добрий день повторіть будь ласка мене звати ніна дуже приємна це київ так це київ а хто це це моя мама дякую до побачення до побачення",
    ),
    "7788cbe4986a55d9253ba0346517f49c97fb55af8b00f5e7ecd0d0f1bc7b1bd0": ("дуже приємно", "дуже приємна"),
}
# The same for the files in which the letter model is sure of its mistake. Only these settle a sure verdict; the proof
# stands in the README table “Recordings the sure letter model mishears”.
MISHEARD_SURE = {
    "a190e16d81bf44ef3d1b0848f9dbc18da155e735ba0a9a1034348e0f696bdb77": ("дуже приємно", "дуже приємна"),
    "1a1c1f7f5bb2f308c82c5aaf8bcc5fc280442c83c66a77a063603a9d9f0d909e": ("дуже приємно", "дуже приємна"),
    "6e5e11652fedab63d644c18f5a8af5911a0f775b6263f69fb36b9d3f5bcc7464": ("дуже приємно", "дуже приємна"),
}
# A person accepted the whole take. Only the missing і reference is settled, by file and words.
# See “Recordings without a measured і” in the course README.
ACCEPTED_WITHOUT_I = {
    "fbb9065b4d05db546fca6d7914796a26ed6b3ce8a8d1c6a7f6c2671df5714012": "добрий вечір як вас звати",
    "299eb58747410dce79593844de52dc60fd3d631bdfb23bb10c48a2b1fc658699": "добрий вечір мене звати ольга",
    "9c3ba16a508804c81c17ee771c4eba35659a8166c5f40acf9106b1f5084ebeeb": "а прізвище",
    "473fd970b02e0428683add6d98a5ee54ed2a4f6c37549197cd1c155f9ba98469": "мельник",
    "0295015cd801bb8dd7f28966fc6585b6a9c80b445fec987c857a1c84fac85b85": "ольга мельник я теж мельник мене звати назар",
    "5e894c0f1bb373515fef011fb9ba94d4889a29632ddc71962cc7b197cdbc9cb0": "добрий вечір як вас звати добрий вечір мене звати ольга а прізвище мельник ольга мельник я теж мельник мене звати назар дуже приємно",
    "7788cbe4986a55d9253ba0346517f49c97fb55af8b00f5e7ecd0d0f1bc7b1bd0": "дуже приємно",
}
# Recordings that are right although an “и” beside “й” measures near “і”: SHA-256 of the file and all its words. The
# proof stands below the same table.
NEAR_Y = {
    "64804dc0b0b07944e9df2130711a57d599a6da36c74d5fcb5f76334191fc66c5": "який яка яке які",
    "bbf80fc543061e9c4c1c96a4134b64a12ac0a9d70bf537b7ee6f9502421106a6": "добре дякую а ти як",
    "4a1968d1d305bb908a257cde78094eef5815ba7eb242f67025cf3035e3ef26ec": "я живу в києві",
    "055e752c5af0aa0aea1454e22ee0a8cc976b89b4f6c0fd77e114f62b51125c8b": "я з канади я живу в києві",
    "826d02ebdcff6888f31f2d3086260835bb648c37225533fcea33fb6d6c6c8cb7": "я з україни я живу в києві",
    "8b63719cbc34458aae9dca3e085d40f2b7574f014694a6b9f8f860da8b307d3b": "я з києва",
    "a46499caecc676a730c4985e54bef480b04a367a32f53bea2109abd554f4479c": "привіт добре а ти як",
    "932050249fb77af1c4757f601c3e8301311185de497f526aad4b992b7ff04a46": "київ",
    "975808aaabbb69e14807ce7f7236c2ee8cbe54f0e1d699468dbbed98be578cd5": "києві",
    "bde9894fb4461eec444539f4aa665c158a35487e18faf94f0ea7f47117127e59": "київ столиця",
    "b2b609096d64dbdce2bd57ef8c346e2aae58e8232169bfe80163153ea564d863": "моє місто київ",
    "a1d3613b87a4b84b2e110888750f13e3523e293d70a87de1316a2b1397225571": "це київ",
    "6051e01077d13b3a683b0a434de810516957ecb270e171e5657b8d97a817b705": "привіт як справи привіт нормально дякую а ти як добре бувай бувай",
    "8f40b4bc0bdb24c2ac1031c0220f61567f036020e511a803e382cfc86bbc3449": "києві",
    "e2ba8a87c85048c7b1b621c8c4e306ad8839b414c5b7bf803b097830fbbe06d4": "я живу в києві",
    "b4bb7f8e88e0c6c7b2fb8ee9386e7f46de22823e3f6459205880f6d7f94c810f": "добрий день як вас звати добрий день повторіть будь ласка як вас звати мене звати марія де ви живете я живу в києві дякую ось журнал дуже дякую до побачення до побачення",
    "802c4da4e641cb2b53a404640e320771c131321854a63b4ca7deb13cf30c654c": "моє місто київ",
    "21bf3a3893cc41f2f86341cfc1db2af36811a5293fe670ef3654b847c3fb3404": "київ столиця",
}
# Each listener-confirmed и is bound to the SHA-256, all the words and the zero-based place in letters(text).
# Each row's proof stands below “Near vowels confirmed by listening” in the course README.
MISHEARD_VOWEL = {
    ("d0e4cdb45417818fbbb4ecc823f7c07f0f30ea5296c159cdf883aa5718132024", "три два один а де кіт він там", 2),
    (
        "752b187010ff65bd69bf29f0c1a4bc5c6e8e5ef73b193af66d28839b895d5ae1",
        "привіт привіт сік так будь ласка дякую будь ласка",
        2,
    ),
    (
        "5f66f240e811b265b651c6d391fb2e7ead2bd681cec6e5dc937dd6f15d2d174d",
        "як тебе звати мене звати ніна дуже приємно",
        23,
    ),
    ("0867d3c46d7f95694ca99d1699d7b2a136c3382fc586358c94556512e0077fb5", "мене звати ніна", 9),
    (
        "46608b617e61b4f75bec4c656d850b9b0cd097435a8dbd0e1bd916e900da1587",
        "привіт як справи привіт добре а ти як добре а де віра вона там де банк дякую",
        33,
    ),
    ("fde64fd3b7c29e23d294f815b8b6c8a3025429171a2a3122728741a8f64f0cfa", "це вхід ні це вихід вхід там", 15),
    ("bde9894fb4461eec444539f4aa665c158a35487e18faf94f0ea7f47117127e59", "київ столиця", 9),
    (
        "f7d2098a970ed408f24ce61a37bedd47ff2a0ff9e0fc22cfe1b171b36e77ec0f",
        "добрий вечір як вас звати добрий вечір мене звати ніна а прізвище моє прізвище коваленко ніна коваленко так дякую",
        48,
    ),
    (
        "9b9ad19003d163a8cafa11b053fc1029aae8589911c5e6e36550e81ab5bb71c5",
        "добрий день мене звати марія добрий день мене звати повторіть будь ласка мене звати ніна а хто це це моя мама",
        82,
    ),
    ("e21e22d59bd054761006d7adb85f93b70e7f6679e2a8c74258e6dbebaa0077cb", "мене звати ніна", 9),
    ("93a07a1220e91aeb528d5d4f0bd47a7c10521dd5a76b2bc12107dfb52b4a79b0", "мене звати ніна", 9),
    (
        "6f7d460a6d2a76471dc5cf5352ef1806b5f3e8950b9d8b8e27279d55e92fe303",
        "привіт як тебе звати мене звати андрій дуже приємно мене звати ніна",
        2,
    ),
    ("0164ebe4cfcb4ea75cc45863b4c3a3b4d7aaaa759b53f6dbe4e0f40dc681a4b3", "мене звати ніна", 9),
    (
        "0506d2e78fb9696f0dea587c87b6607e984b2dd4e488ce871172d83eb0c9cbb2",
        "хто це це моя мама а це це мій тато а де ти ось я а це мій кіт",
        42,
    ),
    (
        "db9750a31f29130d4e523cd7105534c8a9bbf2d1034d04ac9ad40d185ce67de3",
        "добрий день добрий день мене звати олена як вас звати мене звати іван дуже приємно",
        63,
    ),
    (
        "145cc0d2383adda1b1f5e758175a309ac3306cee5f0194594809ddae0977e492",
        "хто там це віра привіт привіт як тебе звати мене звати ніна дуже приємно",
        53,
    ),
    ("3579c4927f537a369c07dec4cbd653b55171d0c920bceb1b8ca50fdb20f4df23", "мене звати ніна", 9),
    ("9f8b776b105f786c6aebb629c227f47c689216b1a4ae7b40978cc8a9b7f847fe", "це київ", 4),
    ("e763a560ad88f70ec6930344ae87f160c2b29d511da656fc1e46eaf90782f341", "так це київ", 8),
    (
        "3acb7daedf48b4680d683e3bf05b88ce9ff2d3096a22cf39f9f7ad29f2582c62",
        "добрий день мене звати марія як вас звати добрий день повторіть будь ласка мене звати ніна дуже приємно це київ так це київ а хто це це моя мама дякую до побачення до побачення",
        84,
    ),
    (
        "3acb7daedf48b4680d683e3bf05b88ce9ff2d3096a22cf39f9f7ad29f2582c62",
        "добрий день мене звати марія як вас звати добрий день повторіть будь ласка мене звати ніна дуже приємно це київ так це київ а хто це це моя мама дякую до побачення до побачення",
        108,
    ),
    (
        "3acb7daedf48b4680d683e3bf05b88ce9ff2d3096a22cf39f9f7ad29f2582c62",
        "добрий день мене звати марія як вас звати добрий день повторіть будь ласка мене звати ніна дуже приємно це київ так це київ а хто це це моя мама дякую до побачення до побачення",
        120,
    ),
    ("7639e234aea4931a291a395aed7bde5a41efa5cde8dc70dbab6ac20fe448d3a9", "як справи добре а ти як", 19),
}
# Recordings that clearly say their word although no resonance of a vowel can be measured: SHA-256 of the file and all
# its words. The proof stands below “Words whose vowels cannot be measured” in the course README.
UNMEASURED = {
    "7d40b344423c50e91834f3759b97c4238ad08c06145c7b7b06286dd9062401d5": "ніна",
}
# Each confirmed ending is bound to the SHA-256, all the words and the measured fade in ms.
WHOLE_ENDS = {
    "50ce9dc43a04ffb2d2a1bb63939747e9e6e93a308719020f3bf63c293f0b61b6": ("о", 40),
    "bab0ebc0a45c03f5a55d203477ca0799b1fab08f6875e7f3cacff8afd7975f82": ("до побачення", 40),
    "8b0e926d9b91290d9d551c4be0a4b6d0eeb383b601e691769e811f444a0c5533": ("добрий день добрий день хліб будь ласка це все і сік ось хліб а ось сік дякую до побачення до побачення", 40),
    "b5db7bdde879ac03110e119e23c530e7c4255e4c4eda7b863d7014135cb836fd": ("добрий день як вас звати добрий день повторіть будь ласка як вас звати мене звати марія я живу в києві дякую ось будь ласка дуже дякую до побачення будь ласка до побачення", 40),
    "6fa268c23ee0cc29ccaa0ef63f73885a016068fe5b4b47c8039fc6190da3540a": ("я живу в", 20),
    "9127cbd7df522c74d0cb7d7f1c3b240cbe1827d89ecd3df1f4fedb66620c6dee": ("живу", 30),
    "95512a3f2b3c345f04eadfa5acd37cfe870bb08fec55699421ebf3b209f7a1b5": ("у", 40),
    "36a2938cb57ba854408b131489fd9c4242c18f565c045618a029c92d1dea0840": ("а де віра вона там", 40),
    "f8ed20b26730351212a9af1a819e974711cd9945d8672aee3612b2210464490a": ("до побачення", 40),
    "145cc0d2383adda1b1f5e758175a309ac3306cee5f0194594809ddae0977e492": ("хто там це віра привіт привіт як тебе звати мене звати ніна дуже приємно", 40),
    "cc4a4eb473be1c2c6f0dcf657988cce3ce7d0ce0d93147e03ee42e3e8cbe8e58": ("так це він", 40),
    "1ba763bfb58c8c01f6193e0488fe7130ec60f1e968390ddb7ed8da0f1956decb": ("дякую", 30),
    "d595e6540ca3bf2862c5128ddc1acbaf449eecbceb06ba7c37239c35e95584d6": ("добрий день це вхід добрий день ні це вихід вхід там ще зачинено дякую будь ласка дякую", 30),
    "8f192523b146b7537d60e0dfd64c60e0fd531666bc4fd14c230d3cc1c8df1384": ("це кафе", 40),
}


def letters(text: str) -> str:
    """The Ukrainian of a label as the model writes it: small letters, no stress marks, one space between words."""
    return " ".join(re.findall(r"[а-щьюяєіїґ'-]+", re.sub("[’ʼ]", "'", text.replace(ACUTE, "").lower())))


def stressed(text: str) -> set[int]:
    """Places in ``letters(text)`` that carry the stress; the only vowel of a word carries it without a mark."""
    found, place = set(), 0
    for word in re.findall(rf"[а-щьюяєіїґ'{ACUTE}-]+", re.sub("[’ʼ]", "'", text.lower())):
        bare = word.replace(ACUTE, "")
        marks = {len(word[: m.start()].replace(ACUTE, "")) - 1 for m in re.finditer(ACUTE, word)}
        only = [i for i, letter in enumerate(bare) if letter in VOWELS]
        found |= {place + i for i in marks or (only if len(only) == 1 else [])}
        place += len(bare) + 1
    return found


def sayable(text: str) -> bool:
    """Whether the text can be heard as written; the name of a consonant, “бе” for “б”, cannot."""
    return any(letter in VOWELS for letter in letters(text))


def bark(hertz: float) -> float:
    """Equal steps on this scale are equal steps to the ear (Traunmüller 1990)."""
    return 26.81 * hertz / (1960 + hertz) - 0.53


# ---------- Listening: needs the model ----------


def _score(answers: Any, places: list[int], blank: int) -> float:
    """How well a spelling explains the recording: the logarithm of its probability (CTC)."""
    import numpy

    line = numpy.array([blank] + [x for place in places for x in (place, blank)])
    skip = numpy.zeros(len(line), bool)
    skip[2:] = (line[2:] != blank) & (line[2:] != line[:-2])
    state = numpy.full(len(line), -numpy.inf)
    state[:2] = answers[0, line[:2]]
    for moment in answers[1:]:
        one = numpy.r_[-numpy.inf, state[:-1]]
        two = numpy.where(skip, numpy.r_[-numpy.inf, -numpy.inf, state[:-2]][: len(line)], -numpy.inf)
        state = numpy.logaddexp(numpy.logaddexp(state, one), two) + moment[line]
    return max(float(numpy.logaddexp(state[-1], state[-2])), -1e6)  # a recording shorter than the spelling


def _places(answers: Any, places: list[int], blank: int) -> list[float]:
    """The moment of each letter in seconds, on the best path; empty when the recording is too short for the letters."""
    import numpy

    line = numpy.array([blank] + [x for place in places for x in (place, blank)])
    n, minus = len(line), -numpy.inf
    skip = numpy.zeros(n, bool)
    skip[2:] = (line[2:] != blank) & (line[2:] != line[:-2])
    state, back = numpy.full(n, minus), numpy.zeros((len(answers), n), int)
    state[:2] = answers[0, line[:2]]
    for t in range(1, len(answers)):
        two = numpy.where(skip, numpy.r_[minus, minus, state[:-2]][:n], minus)
        ways = numpy.stack([state, numpy.r_[minus, state[:-1]], two])
        back[t] = ways.argmax(0)
        state = ways.max(0) + answers[t, line]
    if max(state[-1], state[-2]) == minus:
        return []
    at = n - 1 if state[-1] > state[-2] else n - 2
    when: list[list[int]] = [[] for _ in places]
    for t in range(len(answers) - 1, -1, -1):
        if at % 2:
            when[at // 2].append(t)
        at -= back[t, at]
    return [float(numpy.mean(moments)) * STEP + 0.0125 - QUIET for moments in when]


def one_sound_away(word: str, strong: set[int]) -> list[str]:
    """Each spelling with one wrong sound, and the word without its first or last sound."""
    found = []
    for i, letter in enumerate(word):
        for other in NEAR.get(letter, ""):
            if letter == "а" and i in strong:
                continue  # nobody says “о” for a stressed “а”
            if i not in strong and WEAK.get(letter) == other:
                continue
            found.append(word[:i] + other + word[i + 1 :])
        # Beside a consonant the voice may change by rule. The preposition “з” leans on the next word: “з Канади” with “с”.
        leans = f" {word}"[i : i + 3] == " з " and word[i + 2 : i + 3] in VOICELESS
        if letter in VOICED and not leans and not {*word[max(i - 1, 0) : i], *word[i + 1 : i + 2]} - {*VOWELS, " "}:
            found.append(word[:i] + VOICED[letter] + word[i + 1 :])
        if letter == "ь":
            found.append(word[:i] + word[i + 1 :])
        elif letter in SOFT and word[i + 1 : i + 2] in ("", " "):
            found.append(word[: i + 1] + "ь" + word[i + 1 :])
    if len(word) > 1:
        found += [word[1:].strip(), word[: -2 if word.endswith("ь") else -1].strip()]
    return [other for other in found if other]


def _formants(samples: Any, start: float, end: float) -> tuple[float, float] | None:
    """The two resonances that make a vowel, in Bark, between two moments; None when it is unclear."""
    import numpy
    from scipy.signal import resample_poly

    if not len(samples):
        return None
    found = []
    for top in (5000, 5400, 5800):  # voices differ in size, so three settings must agree
        sound = resample_poly(samples, top // 100, 80)
        sound = numpy.append(sound[0], sound[1:] - 0.94 * sound[:-1])
        half = int(0.0125 * 2 * top)
        middles = (numpy.arange(start, end, 0.005) * 2 * top).astype(int)
        middles = middles[(middles >= half) & (middles < len(sound) - half)]
        if len(middles) < 4:
            return None
        frames = numpy.stack([sound[m - half : m + half] for m in middles])
        loud = (frames**2).mean(1)
        frames = frames[loud > 0.25 * loud.max()] * numpy.hamming(2 * half)
        ahead, behind, filters = frames[:, 1:], frames[:, :-1], numpy.ones((len(frames), 1))
        for _ in range(10):  # linear prediction after Burg
            k = -2 * (ahead * behind).sum(1) / ((ahead**2).sum(1) + (behind**2).sum(1) + 1e-12)
            filters = numpy.pad(filters, ((0, 0), (0, 1)))
            filters = filters + k[:, None] * filters[:, ::-1]
            ahead, behind = (ahead + k[:, None] * behind)[:, 1:], (behind + k[:, None] * ahead)[:, :-1]
        companion = numpy.zeros((len(frames), 10, 10))
        companion[:, 0] = -filters[:, 1:]
        companion[:, numpy.arange(1, 10), numpy.arange(9)] = 1
        pairs = []
        for roots in numpy.linalg.eigvals(companion):
            roots = roots[(roots.imag > 0) & (-numpy.log(abs(roots) + 1e-9) * 2 * top / numpy.pi < 700)]
            hertz = numpy.sort(numpy.angle(roots) * top / numpy.pi)
            low, high = hertz[(hertz > 150) & (hertz < 700)], hertz[(hertz > 1300) & (hertz < 3400)]
            if len(low) and len(high):
                pairs.append((bark(low[0]), bark(high[0])))
        if len(pairs) < 3:
            return None
        found.append(numpy.median(pairs, axis=0))
    if numpy.ptp([second for _, second in found]) > 1:
        return None
    first, second = numpy.median(found, axis=0)
    return round(float(first), 2), round(float(second), 2)


def hear(answers: Any, samples: Any, text: str, vocabulary: dict[str, int], blank: int) -> dict[str, Any]:
    """The facts about one recording: what the model writes, which wrong spelling comes nearest and by how much
    (above zero it fits better than the word), and the measured vowels with their places in the word.
    For a phrase only “и” and “і” are measured."""
    word, strong = letters(text), stressed(text)

    def fit(spelling: str) -> float:
        line = [vocabulary["|" if letter == " " else letter] for letter in spelling]
        return max(_score(answers, line, blank), _score(answers, [*line, vocabulary["|"]], blank))

    names, said, last = {number: letter for letter, number in vocabulary.items()}, "", blank
    for number in answers.argmax(1):
        if number not in (last, blank):
            said += names[int(number)]
        last = number
    said, own = letters(said.replace("|", " ")), fit(word)  # one space, also after a pause
    by, instead = max((fit(other) - own, other) for other in one_sound_away(word, strong) or [word])
    when = _places(answers, [vocabulary["|" if letter == " " else letter] for letter in word], blank)
    vowels = []
    for i, letter in enumerate(word):
        if when and (letter in "иі" or (" " not in word and letter in VOWELS)):
            start = max(when[i] - 0.08, when[i - 1] + STEP if i else 0, 0)
            end = min(when[i] + 0.14, when[i + 1] if i + 1 < len(word) else 1e9)
            if measured := _formants(samples, start, end):
                vowels.append([i, *measured])
    away = (fit(said) - own) / len(word) if said else 0.0
    return {
        "said": said,
        "instead": instead,
        "by": round(by, 1),
        "away": round(away, 2),
        "vowels": vowels,
    }


def hear_stress(answers: Any, text: str, vocabulary: dict[str, int], blank: int) -> list[list[float]]:
    """For each word of two syllables or more: where its stress is, the likeliest other place for it, and by how much
    that explains the recording better. ``answers`` come from the model that writes “+” before the stressed vowel."""
    whole, strong, found, start = letters(text), stressed(text), [], 0

    def fit(places: set[int]) -> float:
        spelling = "".join("+" * (i in places) + ("|" if letter == " " else letter) for i, letter in enumerate(whole))
        line = [vocabulary[sign] for sign in spelling.replace("'", "’") if sign in vocabulary]  # it knows no hyphen
        return _score(answers, line, blank)

    for word in whole.split():
        vowels = {start + i for i, letter in enumerate(word) if letter in VOWELS}
        start += len(word) + 1
        own = vowels & strong
        if len(vowels) > 1 and len(own) == 1:
            by, other = max((fit(strong - own | {place}), place) for place in vowels - own)
            found.append([*own, other, round(by - fit(strong), 1)])
    return found


def hear_all(recordings: Iterable[tuple[Path, str]]) -> Iterator[dict[str, Any]]:
    """Facts for each recording with its text. Runs on the processor; about two seconds for a word."""
    import numpy
    import torch
    from av import FFmpegError
    from faster_whisper import decode_audio
    from huggingface_hub import hf_hub_download
    from transformers import Wav2Vec2ForCTC

    torch.set_num_threads(min(4, torch.get_num_threads()))  # the machine has other work
    models = []
    for name, revision in ((MODEL, REVISION), (STRESS_MODEL, STRESS_REVISION)):
        signs = json.loads(Path(hf_hub_download(name, "vocab.json", revision=revision)).read_text(encoding="utf-8"))
        models.append((Wav2Vec2ForCTC.from_pretrained(name, revision=revision).eval(), signs, signs["[PAD]"]))
    for path, text in recordings:
        try:
            samples = numpy.asarray(decode_audio(str(path), sampling_rate=RATE))
        except FFmpegError:  # not a sound file; a long list goes on without it
            samples = numpy.zeros(0, numpy.float32)
        padded = numpy.pad(samples, int(QUIET * RATE))
        padded = (padded - padded.mean()) / numpy.sqrt(padded.var() + 1e-7)
        sound = torch.tensor(padded, dtype=torch.float32)[None]
        with torch.inference_mode():  # one model after the other
            sounds, stress = (model(sound).logits[0].log_softmax(-1).numpy() for model, *_ in models)
        heard = hear(sounds, samples, text, *models[0][1:])
        yield {**heard, "stress": hear_stress(stress, text, *models[1][1:])}


# ---------- The rules: they run on the facts, in CI too ----------


def _distance(one: Iterable[float], other: Iterable[float]) -> float:
    return math.dist([*one], [*other])


def _strong_i(text: str, fact: dict[str, Any]) -> list[list[float]]:
    word, strong = letters(text), stressed(text)
    return [vowel for i, *vowel in fact["vowels"] if word[i] == "і" and i in strong]


def _middle(vowels: list[list[float]]) -> Centre:
    return statistics.median(v[0] for v in vowels), statistics.median(v[1] for v in vowels)


def unmeasured(speaker: str) -> list[str]:
    """The Google voices of a recording that have no і in ``VOICES`` yet."""
    return [name for name in speaker.split(" and ") if name.startswith("computer-") and name not in VOICES]


def centre_rows(heard: Iterable[tuple[str | None, str, dict[str, Any]]]) -> Iterator[str]:
    """For each single speaker of a list the line that belongs in ``VOICES``, or why there is none."""
    found: dict[str, list[list[float]]] = {}
    for speaker, text, fact in heard:
        if speaker and " and " not in speaker:
            found.setdefault(speaker, []).extend(_strong_i(text, fact))
    for speaker, vowels in sorted(found.items()):
        if len(vowels) < ENOUGH:
            yield f"{speaker}: {len(vowels)} stressed і measured, at least {ENOUGH} are needed"
            continue
        first, second = _middle(vowels)
        yield f'    "{speaker}": ({first:.2f}, {second:.2f}),  # {len(vowels)} stressed і'


def centres(heard: Iterable[tuple[str | None, str, dict[str, Any]]]) -> dict[str | None, Centre | list[Centre]]:
    """Learn stressed і only from individual voices. A conversation needs a reference for every speaker."""
    found: dict[str, list[list[float]]] = {}
    conversations = set()
    for speaker, text, fact in heard:
        if speaker and " and " in speaker:
            conversations.add(speaker)
        elif speaker:
            found.setdefault(speaker, []).extend(_strong_i(text, fact))
    own = {speaker: _middle(vowels) for speaker, vowels in found.items() if len(vowels) >= ENOUGH}
    single = own | VOICES
    result: dict[str | None, Centre | list[Centre]] = {name: point for name, point in single.items()}
    for group in conversations:
        names = group.split(" and ")
        if all(name in single for name in names):
            result[group] = [single[name] for name in names] + [
                CONVERSATION_VOICES[name] for name in names if name in CONVERSATION_VOICES
            ]
    return result


def stress_doubts(text: str, fact: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Each word whose stress the model hears on another vowel: the word as printed, the word as heard, the reason."""
    word, found = letters(text), []
    for own, other, by in fact["stress"]:
        if by <= OTHER_STRESS:
            continue
        heard, right = (f"{word[: i + 1]}{ACUTE}{word[i + 1 :]}" for i in (int(other), int(own)))
        start, end = word.rfind(" ", 0, int(own)) + 1, word.find(" ", int(own))
        printed, said = (whole[start : end + 1 if end > 0 else None].strip() for whole in (right, heard))
        found.append((printed, said, f"the stress sounds like “{heard}”, not “{right}”"))
    return found


def misheard_stress(fact: dict[str, Any], printed: str, heard: str) -> bool:
    """Whether the doubt is the proven mistake of the stress model in this very file."""
    digest = fact.get("sha256", "")
    return MISHEARD.get(digest) == (printed, heard) or (digest, printed, heard) in MISHEARD_ALSO


def known_unmeasured(word: str, fact: dict[str, Any]) -> bool:
    return UNMEASURED.get(fact.get("sha256", "")) == word


def known_near_y(word: str, fact: dict[str, Any]) -> bool:
    return NEAR_Y.get(fact.get("sha256", "")) == word


def sounds_like(fact: dict[str, Any]) -> str:
    """The words that the letter model hears instead of the printed ones."""
    said = fact["said"]
    return str(fact["instead"] if said and fact["away"] <= ODD else said)


def sure(fact: dict[str, Any]) -> bool:
    """Whether the letter model is sure that the recording says something else."""
    return bool(fact["by"] > WRONG or fact["away"] > OTHER_WORD)


def misheard_sound(word: str, fact: dict[str, Any]) -> bool:
    """Whether the only doubt about the sounds is the proven mistake of the letter model in this very file. A verdict
    that is sure still counts, except in ``MISHEARD_SURE``, and so does another sound."""
    table = MISHEARD_SURE if sure(fact) else MISHEARD_SOUND
    known = table.get(fact.get("sha256", "")) == (word, sounds_like(fact))
    return known and (not fact["said"] or fact["by"] > UNSURE or fact["away"] > ODD)


def fast_end(text: str, fact: dict[str, Any], computer: bool) -> bool:
    """Older receipts without a fade measurement keep their original verdict."""
    ending = letters(text).rstrip("ь")[-1:]
    whole = computer and fact.get("rest_ms", 0) >= REST
    return bool("fall_ms" in fact and fact["fall_ms"] <= FAST and not whole and ending and ending in VOWELS + "вйлмнр")


def judge(
    text: str, fact: dict[str, Any], centre: Centre | list[Centre] | None, computer: bool = False, *,
    speaker: str | None = None, raw: str | None = None, notes: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    """What is wrong with a recording, and what a person must listen to. ``MISHEARD`` settles a doubt about the stress,
    ``MISHEARD_SOUND`` one about a sound, and ``NEAR_Y`` and ``MISHEARD_VOWEL`` one about an “и”.
    A ``computer`` voice often ends fast,
    and is whole when a quiet room follows."""
    word, strong = letters(text), stressed(text)
    wrong: list[str] = []
    doubtful: list[str] = []
    if fast_end(text, fact, computer):
        proof = measured.end_note(fact.get("raw_end"), raw) if computer else None
        if computer and not proof and WHOLE_ENDS.get(fact.get("sha256", "")) == (word, fact["fall_ms"]):
            proof = "the course README proves the whole end"
        if not proof:
            doubtful.append(f"the end of “{word}” may be cut off (fades in {fact['fall_ms']} ms)")
        elif notes is not None:
            notes.append(f"“{word}” fades in {fact['fall_ms']} ms, but {proof}")
    if not fact["said"]:
        if not misheard_sound(word, fact):
            wrong.append(f"says nothing, not “{word}”")
    elif (fact["by"] > UNSURE or fact["away"] > ODD) and not misheard_sound(word, fact):
        (wrong if sure(fact) else doubtful).append(f"says “{sounds_like(fact)}”, not “{word}”")
    if centre is None and not wrong and not doubtful and "и" in word:
        reason = f"no measured і for {speaker or 'the speaker'} of “{word}”"
        if new := unmeasured(speaker or ""):
            reason += f"; to measure {' and '.join(new)}, list its single lines with a stressed і and run: {MEASURE}"
        if ACCEPTED_WITHOUT_I.get(fact.get("sha256", "")) != word:
            doubtful.append(reason)
        elif notes is not None:
            notes.append(f"{reason}; a person accepted the whole take")
    references = [centre] if isinstance(centre, tuple) else centre or []
    for i, *vowel in fact["vowels"] if references else []:
        if word[i] != "и" or (distance := min(_distance(vowel, ref) for ref in references)) >= CLOSE:
            continue
        whose = "the same speaker" if len(references) == 1 else "one of the speakers"
        reason = f"the и of “{word}” sounds like і: {distance:.1f} Bark from the і of {whose}"
        beside_y = {*word[:i].rstrip()[-1:], *word[i + 1 :].lstrip()[:1]} & {*"йєїюя"}  # “и” comes near “і” by itself
        if i in strong and distance < SAME and not beside_y and " " not in word:  # a phrase blurs its vowels
            wrong.append(reason)
        elif (i in strong and not (beside_y and known_near_y(word, fact))) or (distance < SAME and not beside_y):
            if (fact.get("sha256"), word, i) not in MISHEARD_VOWEL:
                doubtful.append(reason)
            elif notes is not None:
                notes.append(f"{reason}, but the course README proves the и")
    doubtful += [
        reason
        for printed, heard, reason in stress_doubts(text, fact)
        if not misheard_stress(fact, printed, heard)
    ]
    return wrong, doubtful


def told_apart(one: str, other: str) -> int | None:
    """The place where two words differ, if the ear must tell them apart by one near sound: “дім”, “дим”; “рис”, “рись”."""
    one, other = sorted((letters(one), letters(other)), key=len)
    if one + "ь" == other:
        return len(one)
    places = [i for i, pair in enumerate(zip(one, other, strict=False)) if pair[0] != pair[1]]
    if len(one) != len(other) or len(places) != 1:
        return None
    a, b = (word[places[0]] for word in (one, other))
    near = {a, b} <= {*VOWELS} or b in NEAR.get(a, "") or a in NEAR.get(b, "") or VOICED.get(a) == b
    return places[0] if near else None


def judge_pair(
    one: tuple[str | None, str, dict[str, Any]], other: tuple[str | None, str, dict[str, Any]]
) -> tuple[list[str], list[str]]:
    """The same for two recordings, (speaker, text, facts), which an exercise asks the learner to tell apart."""
    place = told_apart(one[1], other[1])
    if place is None:
        return [], []
    names = f"“{letters(one[1])}” and “{letters(other[1])}”"
    if not one[0] or one[0] != other[0]:
        return [f"{names} must be told apart by ear, but one speaker does not say both"], []
    if {letters(text)[place : place + 1] for _, text, _ in (one, other)} == {"е", "и"} and all(
        place not in stressed(text) for _, text, _ in (one, other)
    ):
        return [], [f"{names} differ only in unstressed е and и"]
    sounds = [next((vowel for i, *vowel in fact["vowels"] if i == place), None) for _, _, fact in (one, other)]
    if {letters(text)[place : place + 1] for _, text, _ in (one, other)} != {"и", "і"}:
        return [], []  # the spellings were compared for each recording
    if None in sounds:
        return [], [f"{names} must be told apart by ear, but a vowel could not be measured"]
    distance = _distance(*(sound or [] for sound in sounds))
    reason = f"{names} must be told apart by ear, but their vowels are only {distance:.1f} Bark apart"
    return ([reason], []) if distance < SAME else ([], [reason] if distance < CLOSE else [])


# ---------- For a person, and for a plain list ----------


def listening_page(rows: Iterable[tuple[str, Path, str]]) -> str:
    """One file that plays each doubtful recording: (word, file, what to listen for)."""
    kinds = {".mp3": "mpeg", ".ogg": "ogg", ".oga": "ogg", ".opus": "ogg", ".wav": "wav", ".m4a": "mp4"}
    items = "".join(
        f'<li><p lang="uk"><b>{escape(word)}</b> <small>{escape(path.name)}</small></p><p>{escape(reason)}</p>'
        f'<audio controls src="data:audio/{kinds.get(path.suffix.lower(), "mpeg")};base64,'
        f'{base64.b64encode(path.read_bytes()).decode()}"></audio></li>'
        for word, path, reason in rows
    )
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        "<title>Recordings to listen to</title><style>body{font:18px sans-serif;max-width:40em;margin:2em auto;"
        "padding:0 1em}li{margin:1.5em 0}b{font-size:1.4em}</style><h1>Recordings to listen to</h1>"
        f"<p>Does the recording clearly say the word?</p><ol>{items}</ol></html>\n"
    )


def _rank(source: str) -> int:
    """Anna Ohoiko comes first, then the people of Wikimedia Commons, then any other voice."""
    from scripts.a1_course.sound import ANNA, COMMONS

    return next((n for n, start in enumerate((ANNA, COMMONS)) if source.startswith(start)), 2)


def main(argv: list[str] | None = None) -> int:
    from scripts.a1_course.sound import COMPUTER_SOURCES, measure, median_loudness, recording_faults

    parser = argparse.ArgumentParser(
        description="Listen to a plain list of recordings and say which do not clearly say their word.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  .venv/bin/python -m scripts.a1_course.vowels words.tsv --facts heard.jsonl --page doubts.html\n"
        "  .venv/bin/python -m scripts.a1_course.vowels new-voice.tsv --centres\n"
        "The list has one recording on a line, with tabs: file, word with its stress mark, speaker, source address.\n"
        "Speaker and source may be empty. Without a measured “і” for that speaker, “и” needs a listener.\n"
        "Outputs: for each recording “good”, “doubtful” or “wrong”, the word, the file and the reason. “use” marks the\n"
        "recording to take for a word: the best result, then Anna Ohoiko before Wikimedia Commons before others.\n"
        "With --centres the output ends with the middle of the stressed “і” of each speaker, as a line for VOICES in this\n"
        "file. It counts single lines only, never a whole conversation. Nothing is written into the file.\n"
        "With --facts a run that was stopped goes on where it was: a file that did not change is not heard again.\n"
        "Exit codes: 0 nothing wrong, 1 at least one wrong recording, 2 wrong use.\n"
        "Related: scripts/a1_course/check.py (whole lessons), plans/a1-course/README.md",
    )
    parser.add_argument("list", type=Path, help="the list; files are looked up beside it")
    parser.add_argument("--facts", type=Path, help="keep what was heard in this file, one JSON object on a line")
    parser.add_argument("--page", type=Path, help="write a page that plays each doubtful recording")
    parser.add_argument("--centres", action="store_true", help="also print the measured “і” of each speaker for VOICES")
    args = parser.parse_args(argv)
    if not args.list.is_file():
        print(f"vowels: no list {args.list}", file=sys.stderr)
        return 2
    with args.list.open(encoding="utf-8", newline="") as lines:
        table = [[*row, "", "", ""][:4] for row in csv.reader(lines, delimiter="\t", quoting=csv.QUOTE_NONE) if row]
    rows = [(args.list.parent / name, text, speaker or None, source) for name, text, speaker, source in table]
    for path, text, *_ in rows:
        if not path.is_file() or not sayable(text):
            print(f"vowels: no such file or no Ukrainian word: {path} “{text}”", file=sys.stderr)
            return 2
    keys = [f"{hashlib.sha256(path.read_bytes()).hexdigest()} {text}" for path, text, *_ in rows]
    known: dict[str, dict[str, Any]] = {}
    if args.facts and args.facts.is_file():
        with args.facts.open(encoding="utf-8") as lines:
            for line in lines:
                entry = json.loads(line)
                if "stress" in entry:  # else it is from before the stress was heard
                    known[entry.pop("key")] = entry
    new = {key: (path, text) for key, (path, text, *_) in zip(keys, rows, strict=True) if key not in known}
    for key, fact in zip(new, hear_all(new.values()) if new else [], strict=True):
        known[key] = fact
        if args.facts:
            with args.facts.open("a", encoding="utf-8") as out:
                out.write(json.dumps({"key": key, **fact}, ensure_ascii=False) + "\n")
    # The cache holds model answers. Measure even cached takes so older lists get today's checks.
    facts = [known[key] | measure(path) for key, (path, *_) in zip(keys, rows, strict=True)]
    loudness = median_loudness(facts)
    middle = centres((speaker, text, fact) for (_, text, speaker, _), fact in zip(rows, facts, strict=True))
    results = []
    for (path, text, speaker, source), fact in zip(rows, facts, strict=True):
        wrong, doubtful = judge(text, fact, middle.get(speaker), source in COMPUTER_SOURCES, speaker=speaker)
        wrong.extend(recording_faults(fact, loudness))
        results.append((2 if wrong else 1 if doubtful else 0, _rank(source), path, text, "; ".join(wrong + doubtful)))
    best: dict[str, tuple[int, int, Path, str, str]] = {}
    for result in results:
        best[result[3]] = min(best.get(result[3], result), result, key=lambda r: r[:2])
    for result in results:
        state, _, path, text, reason = result
        use = "use" if state < 2 and best[text] is result else ""
        print("\t".join((("good", "doubtful", "wrong")[state], text, str(path), use, reason)))
    if args.centres:
        print(*centre_rows((speaker, text, fact) for (_, text, speaker, _), fact in zip(rows, facts, strict=True)), sep="\n")
    if args.page:
        args.page.write_text(listening_page((r[3], r[2], r[4]) for r in results if r[0] == 1), encoding="utf-8")
    return 1 if any(result[0] == 2 for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
