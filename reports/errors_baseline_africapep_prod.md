# Errors on the test split: baseline_africapep_prod

Threshold 0.750. False positives: 690. False negatives: 1447.
Names are public Wikidata labels and aliases of office holders. QIDs link to the source.

## Highest-scoring false positives (top 25)

| score | name a | name b | kind | QIDs |
|---|---|---|---|---|
| 1.000 | Abdourahmane Sy | Abdourahmane Sow | hard_block | Q2821404 / Q2821403 |
| 1.000 | Ojo R. Olasegun | Hon. Ojo Oluwasegun .S | hard_given | Q120798250 / Q139795744 |
| 1.000 | Seydou Ellmane Diarra | Seydou Elimane Diarra | hard_surname | Q134728964 / Q1394077 |
| 1.000 | Mohamed Lotfy | Lotfy Mahmoud | hard_block | Q60734973 / Q1391705 |
| 1.000 | Moussa Sabo | Moussa Seybou | hard_given | Q111355881 / Q21030771 |
| 1.000 | Chedial Mgonja | Chediel Mgonja | hard_surname | Q105295404 / Q134964051 |
| 1.000 | Josiah D. Hungwe | Josiah Hungwe | hard_surname | Q111283565 / Q111313042 |
| 1.000 | Ralco Mouanda Kitsinga | Ralcoh Mouanda Kitsinga | hard_surname | Q112570937 / Q112661218 |
| 1.000 | Augustin Kontcho Kouomegni | Augustin Kontchou Kouomegni | hard_given | Q134737045 / Q4821116 |
| 1.000 | John K. Koech | John Koech | hard_surname | Q135747685 / Q6243378 |
| 1.000 | Phineas Chiota | Phineas Chihota | hard_given | Q111281727 / Q111312710 |
| 1.000 | Wahab Dosumu | Wahab Dosunmu | hard_block | Q14479598 / Q13140890 |
| 1.000 | Sada Diarra | Seydou Diarra | hard_surname | Q135677706 / Q1394077 |
| 0.964 | Aboubacar Sidiki Camara | Aboubacar Sidiki Mara | hard_given | Q109044655 / Q111699807 |
| 0.957 | Anthony Anenih | Anthony Ani | hard_block | Q4772005 / Q55604042 |
| 0.953 | Samuel Lobai | Samuel Obodai | hard_given | Q135230608 / Q96943509 |
| 0.952 | Mohammed Hassan Abdullahi | Mohammed Hassan Abu | hard_given | Q101245550 / Q131999048 |
| 0.948 | Joseph Mbaye | Joseph Made | hard_given | Q3185352 / Q6285211 |
| 0.947 | Umaru Mohammed | Umaru Mohammed Sani | hard_given | Q7881174 / Q107722879 |
| 0.946 | Idris Mohammed Keta | Idris Mohammed Adem | hard_given | Q111153519 / Q56823143 |
| 0.944 | Abubakar Dahiru | Abubakar Mahdi | hard_given | Q35537514 / Q4670492 |
| 0.940 | Mamadou Boye Bah | Mamadou Billo Bah | hard_surname | Q142420931 / Q112920004 |
| 0.939 | Anthony Forson | Anthony Ofoni | hard_given | Q100795000 / Q139784369 |
| 0.939 | Ephraim Maina | Ephraim Masawi | hard_given | Q5382308 / Q111312685 |
| 0.936 | Ousmane Baldé | Ousmane Bah | hard_given | Q3887482 / Q123980427 |

## Lowest-scoring false negatives (top 25)

| score | name a | name b | kind | QID |
|---|---|---|---|---|
| 0.000 | egwu-ewah,rita ijeoma | IJ | wd_alias | Q141755808 |
| 0.000 | Djoumbé Soudi | Raketaka | wd_alias | Q912157 |
| 0.000 | Pirfa Jingfa | Tyem | wd_alias | Q139802202 |
| 0.000 | Seidu Al-Hassan | Proff | wd_alias | Q106545959 |
| 0.000 | Lilly | Hon. Gogo | wd_alias | Q47494932 |
| 0.111 | Bulus Solomon | Maren | wd_alias | Q35536874 |
| 0.167 | Ngcuka | Mlambo | wd_alias | Q540935 |
| 0.264 | Kambarage | Siervo de Dios Julius Nyerere | wd_alias | Q186525 |
| 0.288 | Julius Nyerere | Kambarage | wd_alias | Q186525 |
| 0.301 | Elizabeth Wathuti | Wanjiru | wd_alias | Q84202572 |
| 0.308 | Mr. II | Joseph Osmund Mbilinyi | wd_alias | Q6928762 |
| 0.333 | Davis Ansah Opoku | OPK | wd_alias | Q108130806 |
| 0.333 | Prime | Theresa Kachindamoto | wd_alias | Q23793885 |
| 0.333 | David Ansah Opoku | OPK | wd_alias | Q108130806 |
| 0.362 | Honourable Kokorwe | Mma Stompie | wd_alias | Q18618887 |
| 0.366 | Michael Bizwick Usi | Dr Manganya | wd_alias | Q6835031 |
| 0.367 | Ezebunwo Nyesom Wike | Wike | wd_alias | Q18354468 |
| 0.368 | Alioune Badara Bèye | Bèye | wd_alias | Q447941 |
| 0.375 | Kitahimbwa | Obugabe bwe Bunyoro | wd_alias | Q715843 |
| 0.379 | Nukrashi | Mahmoud Fahmy El Nokrashy Pasha | wd_alias | Q1391679 |
| 0.384 | Mubarak Abdallah al-Shamikh | Schamich | wd_alias | Q729476 |
| 0.385 | Abd al-Madschid Kubar | Kubar | wd_alias | Q307283 |
| 0.394 | Eraston Kambale Tsongo | Billyson | wd_alias | Q106904634 |
| 0.394 | Eraston_Kambale_Tsongo | Billyson | wd_alias | Q106904634 |
| 0.396 | Abba Kabir Yusuf | Gida-gida | wd_alias | Q91908076 |

## Error counts by pair kind

False positives: {'hard_given': 395, 'hard_surname': 198, 'hard_block': 87, 'random': 10}

False negatives: {'wd_alias': 1127, 'aug_initials': 181, 'aug_reorder': 132, 'aug_title': 6, 'aug_drop_middle': 1}
