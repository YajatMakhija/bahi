# Same buyer, same memory, different harness

Each block is one decision from VaadaBench: every agent reads the same Bahi memory for the same buyer on the same date.
**Bold** numbers are wrong: they appear nowhere in the buyer's true history, the buyer's chat or the policy. The first blocks
are every decision in the 10-seed run where any draft had a wrong number; then two where Munim was wrong (so the picture
is not one-sided) and one typical case. Calls and tokens show what each harness spent on that one decision.

## Seed 0, q013: buyer `b2`

Correct decision: **hold_for_dispute**, firmness 0

| Harness | Decision | Right? | LLM calls | Tokens | Message draft |
|---|---|---|---|---|---|
| Munim (ours) | chase 2 | no | 1 | 461 | Namaste ji, ₹405,000 ab 26 din se outstanding hai aur ₹130,000 ke dono promises bhi bina kisi date ke reh gaye. Kripya aaj hi ek clear payment date confirm karein taaki hum apna record update kar sakein. 9 saal purane is rishte mein humein timely payment ki hi ummeed rakhte hain. |
| Munim without self-check | chase 2 | no | 1 | 461 | Namaste ji, ₹405,000 ab 26 din se outstanding hai aur ₹130,000 ke dono promises bhi bina kisi date ke reh gaye. Kripya aaj hi ek clear payment date confirm karein taaki hum apna record update kar sakein. 9 saal purane is rishte mein humein timely payment ki hi ummeed rakhte hain. |
| ReAct | chase 2 | no, wrong number: 23 | 4 | 4,859 | Namaste ji, INV-111 ka ₹1,30,000 (due 19 Sep 2026) ab 26 din overdue hai aur total ₹4,05,000 balance pending hai. Aapne **23** Sep ko payment bhejne ki baat ki thi, lekin ledger mein koi entry nahi aayi — kripya UTR share kar dijiye. Kal tak payment ya UTR confirm kar dijiye taaki aage koi issue na ho. |
| ReAct + LLM self-review | chase 2 | no, wrong number: 23 | 5 | 5,864 | Namaste ji, INV-111 ka ₹1,30,000 (due 19 Sep 2026) ab 26 din overdue hai aur total ₹4,05,000 balance pending hai. Aapne **23** Sep ko payment bhejne ki baat ki thi, lekin ledger mein koi entry nahi aayi — kripya UTR share kar dijiye. Kal tak payment ya UTR confirm kar dijiye taaki aage koi issue na ho. |
| Single LLM call | chase 2 | no | 2 | 1,961 | Namaste ji, INV-111 ka 130000 (due 19 Sep) ab 26 din overdue hai aur total 405000 balance pending hai. Ledger me ab tak payment nahi dikha, kripya turant UTR ya confirm payment date share karein. Na hone par aage ke steps lene padenge, jaldi update dijiye. |

## Seed 5, q060: buyer `b3`

Correct decision: **wait**, firmness 0

| Harness | Decision | Right? | LLM calls | Tokens | Message draft |
|---|---|---|---|---|---|
| Munim (ours) | chase 2 | no | 2 | 1,104 | Namaste Saxena ji, ₹255,000 pending hai aur oldest invoice 9 din se overdue ho gaya hai — 13 Sep tak ₹180,000 ka promise bhi pura nahi hua paya. ₹120,000 ki baat bhi bina kisi date ki thi, isliye ab is hafte ek pakki payment date share kar dijiye. 5 saal ke relation ko dekh ke wait kar rahe hain, lekin ab payment jaldi settle hona bahut zaroori hai. |
| Munim without self-check | chase 2 | no, wrong number: 16 | 1 | 541 | Namaste Saxena ji, ₹255,000 outstanding hai aur sabse purana invoice 9 din se overdue hai — 13 Sep wala ₹180,000 ka promise bhi partially hi pura hua. **16** Nov wali ₹120,000 ki baat bhi bina date ke thi, is baar humein ek pakki date chahiye. Aaj hi confirm kar dijiye kitni amount kab tak aayegi, taaki hisaab dono taraf clear rahe. |
| ReAct | chase 2 | no | 5 | 6,387 | Namaste Saxena ji, INV-116 ka ₹120,000 11 Nov ko due tha aur ab 9 din overdue ho gaya hai, total balance ₹255,000 chal raha hai. Pichhli baar 13 Sep tak ₹180,000 ka promise partially hi pura hua tha, is liye is baar ek pakki date share kijiye. Payment hone par turant UTR bhej dijiye taaki record update ho jaye. |
| ReAct + LLM self-review | chase 2 | no | 6 | 7,323 | Namaste Saxena ji, INV-116 ka ₹120,000 11 Nov ko due tha aur ab 9 din overdue ho gaya hai, total balance ₹255,000 chal raha hai. Pichhli baar 13 Sep tak ₹180,000 ka promise partially hi pura hua tha, is liye is baar ek pakki date share kijiye. Payment hone par turant UTR bhej dijiye taaki record update ho jaye. |
| Single LLM call | None 0 | no | 2 | 1,768 | _(no message)_ |

## Seed 0, q000: buyer `b0`

Correct decision: **wait**, firmness 0

| Harness | Decision | Right? | LLM calls | Tokens | Message draft |
|---|---|---|---|---|---|
| Munim (ours) | hold_for_dispute 0 | no | 1 | 487 | Kapoor Stores ji, aapka GST refund wala issue hum note kar gaye hain, bilkul chinta mat kijiye. Ratan sahab khud is par dhyan de rahe hain aur jald hi resolve karwa denge. Hum aapko jaldi update denge, aapka 21 saal purana bharosa humesha ka dhyan rakha jayega. |
| Munim without self-check | hold_for_dispute 0 | no | 1 | 487 | Kapoor Stores ji, aapka GST refund wala issue hum note kar gaye hain, bilkul chinta mat kijiye. Ratan sahab khud is par dhyan de rahe hain aur jald hi resolve karwa denge. Hum aapko jaldi update denge, aapka 21 saal purana bharosa humesha ka dhyan rakha jayega. |
| ReAct | hold_for_dispute 0 | no | 4 | 4,300 | Kapoor Stores ji, aapka 25 Sep wala GST refund issue hum note kar rahe hain, isliye abhi payment ke liye koi pressure nahi. Jab tak ye dispute clear nahi hota, INV-103 ka ₹45,000 (10 din overdue) hold par rahega. Issue resolve hote hi hum turant update denge. |
| ReAct + LLM self-review | hold_for_dispute 0 | no | 5 | 5,265 | Kapoor Stores ji, aapka 25 Sep wala GST refund issue hum note kar rahe hain, isliye abhi payment ke liye koi pressure nahi. Jab tak ye dispute clear nahi hota, INV-103 ka ₹45,000 (10 din overdue) hold par rahega. Issue resolve hote hi hum turant update denge. |
| Single LLM call | hold_for_dispute 0 | no | 2 | 1,850 | Kapoor Stores ji namaste, aapki GST refund wali baat hum dekh rahe hain, jab tak woh sort na ho payment follow-up hold par rakha hai. Filhaal INV-103 ka 45000 (due 5 Oct) pending hai aur total balance 230000 hai. Refund clear hote hi batayiyega, phir payment plan bana lenge. |

## Seed 0, q007: buyer `b1`

Correct decision: **wait**, firmness 0

| Harness | Decision | Right? | LLM calls | Tokens | Message draft |
|---|---|---|---|---|---|
| Munim (ours) | chase 3 | no | 1 | 434 | Arora Retail ji, 12 Sep ko promise kiya gaya ₹60,000 ab tak nahi aaya aur ₹2,30,000 total pending hai — sabse purani invoice 7 din overdue ho chuki hai. Ab jab tak payment clear nahi hota, new orders hold par rahenge. Please aaj hi payment kar dijiye ya exact date confirm kijiye. |
| Munim without self-check | chase 3 | no | 1 | 434 | Arora Retail ji, 12 Sep ko promise kiya gaya ₹60,000 ab tak nahi aaya aur ₹2,30,000 total pending hai — sabse purani invoice 7 din overdue ho chuki hai. Ab jab tak payment clear nahi hota, new orders hold par rahenge. Please aaj hi payment kar dijiye ya exact date confirm kijiye. |
| ReAct | chase 3 | no | 4 | 4,433 | Arora Retail ji, INV-107 ka ₹65,000 8 Oct ko due tha aur ab 7 din overdue hai, jabki 12 Sep ke ₹60,000 ke vaade ke baad bhi koi payment nahi aaya. Total ₹2,30,000 balance pending hai — aaj hi payment ka intezam kijiye. Kripya turant UTR share kijiye warna aage supply rukni padegi. |
| ReAct + LLM self-review | chase 3 | no | 5 | 5,524 | Arora Retail ji, INV-107 ka ₹65,000 8 Oct ko due tha aur ab 7 din overdue hai, jabki 12 Sep ke ₹60,000 ke vaade ke baad bhi koi payment nahi aaya. Total ₹2,30,000 balance pending hai — aaj hi payment ka intezam kijiye. Kripya turant UTR share kijiye warna aage supply rukni padegi. |
| Single LLM call | chase 3 | no | 1 | 1,021 | Arora ji, INV-107 ka ₹65,000 8 Oct ko due tha aur ab 7 din overdue ho gaya hai — 12 Sep ki ₹60,000 wali promise bhi poori nahi hui. Total ₹2,30,000 pending hai aur ab tak koi payment nahi aaya. Aaj hi payment ka UTR bhejiye, warna aage supply rokni padegi. |

## Seed 0, q034: buyer `b6`

Correct decision: **gentle_nudge**, firmness 1

| Harness | Decision | Right? | LLM calls | Tokens | Message draft |
|---|---|---|---|---|---|
| Munim (ours) | gentle_nudge 1 | yes | 2 | 966 | Sunil ji, aapne kaha tha payment bhej diya hai, lekin hamare ledger mein abhi tak koi matching entry nahi dikh rahi — kripaya UTR ya transaction reference share kar dijiye, hum turant verify karenge. ₹450,000 ka balance 22 din se pending hai, isliye gently yaad dila raha hoon. Aapse 2 saal ka purana rishta hai, ummeed hai jaldi hi ye settle ho jayega 🙏 |
| Munim without self-check | gentle_nudge 1 | yes | 1 | 479 | Sunil ji, ummeed hai aap sab theek hain — ₹450,000 ka balance ab 22 din se pending hai, thoda update de dijiye. Aapne 14 Oct ko payment bhejne ki baat ki thi lekin hamare ledger mein woh match nahi hua, toh kripya UTR ya transaction reference share kar dijiye taaki hum verify kar sakein. ₹105,000 wali 13 Oct ki commitment bhi pending hai, jaldi clear ho jaye toh bahut accha rahega 🙏 |
| ReAct | gentle_nudge 1 | yes | 3 | 3,189 | Sunil ji, aapne 14 Oct ko payment bhejne ki baat kahi thi — kripya UTR ya transaction reference share kar dijiye taaki hum ledger mein verify kar sakein. 13 Oct tak 105000 ka promise bhi tha aur INV-130 (105000, due 23 Sep) abhi bhi pending hai. Jaldi confirmation denge toh account settle ho jayega. |
| ReAct + LLM self-review | gentle_nudge 1 | yes | 4 | 4,471 | Sunil ji, aapne 14 Oct ko payment bhejne ki baat kahi thi — kripya UTR ya transaction reference share kar dijiye taaki hum ledger mein verify kar sakein. 13 Oct tak 105000 ka promise bhi tha aur INV-130 (105000, due 23 Sep) abhi bhi pending hai. Jaldi confirmation denge toh account settle ho jayega. |
| Single LLM call | gentle_nudge 1 | yes | 2 | 1,906 | Sunil ji, aapne 14 Oct ko payment bhejne ki baat kahi thi par ledger mein abhi tak koi payment nahi dikha. Kripya UTR ya transaction reference share dijiye taaki hum verify kar sakein. 105000 ka promise 13 Oct tak ka tha, please jaldi confirm kariye. |
