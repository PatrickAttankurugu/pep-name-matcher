# Errors on the test split: lightgbm

Threshold 0.385. False positives: 175. False negatives: 394.
Names are public Wikidata labels and aliases of office holders. QIDs link to the source.

## Highest-scoring false positives (top 25)

| score | name a | name b | kind | QIDs |
|---|---|---|---|---|
| 0.988 | Vincent Kemosi Mogaka | Mogaka | hard_block | Q47495194 / Q115690883 |
| 0.984 | John Kumah | John Kweku Kumah | hard_surname | Q54010392 / Q99913069 |
| 0.981 | Richard Sam Quarm | Prof Quarm | hard_block | Q98026554 / Q61694625 |
| 0.981 | Josiah D. Hungwe | Josiah Hungwe | hard_surname | Q111283565 / Q111313042 |
| 0.981 | Ralco Mouanda Kitsinga | Ralcoh Mouanda Kitsinga | hard_surname | Q112570937 / Q112661218 |
| 0.980 | John K. Koech | John Koech | hard_surname | Q135747685 / Q6243378 |
| 0.979 | Laurent Ikenge Lisambola | Laurent-Simon Ikenge Lisambola | hard_block | Q112264046 / Q3218981 |
| 0.976 | Augustin Kontcho Kouomegni | Augustin Kontchou Kouomegni | hard_given | Q134737045 / Q4821116 |
| 0.975 | Chenayimoyo D. Francis Nhema | Chenayimoyo Nhema | hard_surname | Q111281616 / Q111295047 |
| 0.971 | Osvaldo Abreu | Osvaldo Viegas D’Abreu | hard_given | Q97597766 / Q30118193 |
| 0.968 | Ousmane Mohamed Diallo | Ousmane Diallo | hard_surname | Q100250567 / Q136112793 |
| 0.966 | Mahamat Abdelkerim | Mahamat Nour Abdelkerim | hard_surname | Q134993262 / Q2719187 |
| 0.962 | Amadou Mody Diallo | Amadou Diallo | hard_surname | Q135677593 / Q124388053 |
| 0.960 | Fatou Gaye Sarr | Fatou Gaye | hard_given | Q135152695 / Q55671605 |
| 0.959 | Phineas Chiota | Phineas Chihota | hard_given | Q111281727 / Q111312710 |
| 0.957 | Wahab Dosumu | Wahab Dosunmu | hard_block | Q14479598 / Q13140890 |
| 0.956 | Alioune Diop | Dame Diop | hard_surname | Q2837107 / Q109927914 |
| 0.953 | Dunstan Mkapa | Mkapa | hard_block | Q16121934 / Q320156 |
| 0.952 | Mathume Phaahla | Mathume Joseph Phaahla | hard_surname | Q16765336 / Q47530048 |
| 0.950 | Gontran Djono-Djidou-Ahabo | Djono Ahaba | hard_block | Q112074988 / Q112077096 |
| 0.949 | Adame Ba Konaré | Konare | hard_block | Q2824061 / Q313239 |
| 0.948 | Joseph Gibson | Joseph Mbazumutima | random | Q23540984 / Q111914748 |
| 0.946 | Seydou Ellmane Diarra | Seydou Elimane Diarra | hard_surname | Q134728964 / Q1394077 |
| 0.946 | Ibrahim Mohamed | Ibrahim Abu Mohamed | hard_surname | Q134993221 / Q18705300 |
| 0.945 | Umaru Mohammed | Umaru Mohammed Sani | hard_given | Q7881174 / Q107722879 |

## Lowest-scoring false negatives (top 25)

| score | name a | name b | kind | QID |
|---|---|---|---|---|
| 0.003 | Alphonse Voho Sahi | Olivier Guéi Konan | wd_alias | Q2651096 |
| 0.004 | Isidor Bakanja | mártir del escapulario | wd_alias | Q668528 |
| 0.004 | Mohammed Bushara Dousa | Sudan justice minister | wd_alias | Q136304142 |
| 0.004 | Michel Nadim Kalife | Political figure | wd_alias | Q135451432 |
| 0.004 | Mahamat Nour Abdelkerim | hissein Idriss Adam | wd_alias | Q2719187 |
| 0.004 | Afenyo-Markins | Amidu Issahaku Chinnia | wd_alias | Q26464946 |
| 0.004 | Philibert Tsiranana | Père de l'indépendance | wd_alias | Q315944 |
| 0.004 | jules banza mwilambwe | Lieutenant Général des FARDC | wd_alias | Q131747989 |
| 0.004 | Maria Celina Vieira | Tumane Baldé | wd_alias | Q114555154 |
| 0.004 | Bright Msaka | Thanks you bay | wd_alias | Q46623184 |
| 0.004 | jules banza mwilambwe | Lieutenant General of the FARDC | wd_alias | Q131747989 |
| 0.005 | Mohammed Nour Abdelkerim | hissein Idriss Adam | wd_alias | Q2719187 |
| 0.005 | Winnie Muabilu Mualukie | Mamie Ilanga Pole | wd_alias | Q110770624 |
| 0.005 | Margaret Busby | Nana Akua Ackon | wd_alias | Q1894802 |
| 0.005 | Dindi Gowa Nyasulu | Kana Kamwene | wd_alias | Q5277990 |
| 0.006 | terrorista musulman suni | Mohammed Farah Hassan | wd_alias | Q319160 |
| 0.006 | Ludy Kissassunda | João Rodrigues Lopes | wd_alias | Q109358856 |
| 0.006 | Mohammed Nour | hissein Idriss Adam | wd_alias | Q2719187 |
| 0.006 | Prince obioha ndukwe | Okike (strong man | wd_alias | Q136375197 |
| 0.006 | Delly Likunde Litawehe | Mayor of the City | wd_alias | Q141613246 |
| 0.006 | Isidoro Bakanja | mártir del escapulario | wd_alias | Q668528 |
| 0.007 | Amichand Rajbansi | The Bengal Tiger | wd_alias | Q2843271 |
| 0.007 | Avako Melsa | Naima Gule | wd_alias | Q105906038 |
| 0.007 | Lena Noreses | Agnes Kafula | wd_alias | Q15428950 |
| 0.008 | Isaac Ssemakadde | The legal rebel | wd_alias | Q110257569 |

## Error counts by pair kind

False positives: {'hard_block': 57, 'hard_surname': 53, 'random': 34, 'hard_given': 31}

False negatives: {'wd_alias': 394}
