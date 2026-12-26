# Rolex Finder - my model was 99% accurate, until it met the real world

Draft 4. About 10 minutes (1,530 words). Narrated by Phong (own voice), no face. Cream background, green lines, gold highlights, LaTeX text.
Read everything outside the **[Scene]** blocks aloud. Change any line that does not sound like you.
Spine of the video: one architecture diagram that keeps changing, with a real-photo score counter beside it.

---

## 0. On the street

**[Scene: a real photo of someone outside with a Rolex on their wrist, filling the screen. The camera slowly pushes in on the watch, a gold ring closes around it, and the question appears: which one is it?]**

Picture this. You're outside, and you see someone with a really beautiful Rolex on their wrist, and you want to know exactly which one it is. The brand is easy, because it's written on the dial. The model and the reference number are the hard part.

## 1. The demo

**[Scene: the landing-page demo, cut into short shots that follow the voice: Google Images search for "rolex daytona panda", copy, paste, Find, the result with its reference numbers, then the Google search.]**

So here's what you can do. You find a photo of it, copy it, paste it into Rolex Finder, and press Find.

A second later: Daytona. Panda dial. Reference 126500LN. And the closest real photo, to compare it with. And if you don't trust me, which is fair, we only just met, you can click through to Google and check it yourself.

## 2. Who we are

**[Scene: title "Rolex Finder". My author card and Huy's slide in from both sides, then slide away while today's pipeline draws itself. The camera pulls back, the boxes dissolve, and version one starts to form.]**

This is Rolex Finder. I built it with my friend Huy. He built the website from my Figma design. I did the machine learning. Why Rolex? Because I love watches, and my bank account doesn't, so instead of buying one, I taught a computer to stare at them all day.

And this is the architecture behind it. It is not the first one I built. The first one was worse, in a way that took me a while to see.

## 3. Version one

**[Scene: the diagram rewinds to an empty page. A photo rides along the line while each box is built around it: find, straighten, crop, name the family, pick the variant. The camera travels with the photo. The counter climbs to 99.2% and flashes gold.]**

If I asked you to design this, you'd probably come up with something close to what I did. A detector called Grounding DINO finds the watch. Some code rotates it upright and crops the dial. An EfficientNet that I trained names the family, like Submariner or Daytona. And then CLIP, a model that understands both images and text, picks the exact variant from descriptions like "black dial, ceramic bezel".

That's three neural networks on a GPU, and if nobody had used the site for a while, it took about forty seconds to wake up. But the test came back with 99.2 percent accuracy, and I honestly thought I was done.

## 4. The real world says hello

**[Scene: neat studio photos slide away and messy real ones fall onto the page: wrists, shop windows, events. They sort themselves into a small "right" pile and a large "wrong" pile while the counter drops from 99.2% to 33%.]**

Then I tried it on 73 photos taken by actual people, on wrists, behind shop windows, in terrible lighting. Take a guess at how many it got right.

Twenty-four. That's thirty-three percent. The model that was almost perfect on my test was wrong two times out of three on real photos, and it still sounded just as sure of itself.

## 5. How I fooled myself

**[Scene: a wall of shop photos shuffles and splits into "training" and "test". Two different watches, one from each side, slide over each other and line up almost perfectly. 13 of 100 test photos light up. Then the split is rebuilt: matching listings move to one side, look-alikes leave the test, and 13% becomes 0.3%.]**

So, what could have gone wrong, though? What I did was that I took all my photos, I shuffled them, and I put most of them into a training set. The rest of the photos would go into a test set. This process sounds pretty reasonable, it's not just like all the other machine learning processes.

The problem was that this shop takes every photo the same way. Same angle, same light, even the hands are set to the same time. So when I shuffled them photo by photo, one shot could go into the training, and its near identical twin could go into the test. And in fact, around 13 percent of my test photos had a twin like that. So the model could easily get those right, just simply by remembering a photo it had already seen before, without actually learning much about the watch itself.

And every training photo came from the same shop, with the same white background. So in fact, that test only told me how well the model knew that one shop.

And to fix this problem, I rebuilt the split. I kept matching listings on the same side, and threw out the test photos that looked almost the same as a training photo. And eventually, the leak dropped down from 13 percent to 0.3.

## 6. Cleaning up

**[Scene: a perfect studio photo passes through a row of stations and morphs at each one: new background, glare, blur, JPEG noise. A second watch arrives upside down and gets flipped upright. The counter restarts at 38% on a larger photo set, then moves to 54%.]**

Then I fixed the data. I corrected labels, balanced the families, and ruined my clean studio photos on purpose, with blur, glare and random backgrounds, so they'd look like something your phone would take. I also found out that my own code was sometimes flipping watches upside down, so the model had been learning Rolex from the point of view of a bat.

On a larger set of 133 real photos, that took me from 38 percent to 54. Real progress, but not something you'd show to your friends.

## 7. The model I barely trained

**[Scene: the EfficientNet box is lifted out, and CLIP slides into its place, frozen, with one thin gold layer on top. We fly inside it into a slowly orbiting 3D space where photos turn into points. Submariners gather together, Sea-Dwellers settle beside them, and the camera has to pull very far back to find the banana. Then flat planes slice the space into families.]**

Then I noticed that the website was already loading CLIP, which had learned from photos all over the internet, and not just from one shop. So what if I threw away the network I trained, kept CLIP frozen, and only trained one small layer on top?

Here's why that can work. CLIP turns a photo into a long list of numbers, called an embedding, and you can think of it as a position in space. Photos that look alike land close together. So the Daytonas mostly gather on this side, the Submariners mostly on that side, and something like a banana ends up very far away from all of them. The hard work is already done, and my small layer only has to learn where to draw the borders.

It scored 66 percent, against 54 for the network I had trained myself. So a model I had barely trained beat the one I had put all of my effort into, simply because it had already seen the real world. I added some real photos to the training, and on a bigger, harder test, the score settled at around 72.

## 8. Stuck at 72

**[Scene: back to the full diagram. A photo takes a wrong turn at the family box, and the correct variant goes dark behind a closed door. Then a tiny YOLO box races the big detector, wins easily, and takes its place in the diagram. 35 photos without a watch, mostly race cars, pass through it, and only one is stopped.]**

And there it got stuck, because the problem was now the chain itself. If the family guess was wrong, the correct variant was never even considered, and if the crop failed, everything after it failed too.

I tried the easy fix first, and replaced the heavy detector with a tiny YOLO model that was 270 times faster. I was very proud of it, until I showed it 35 photos with no watch in them, mostly race cars, because searching for Rolex Daytona also gives you the race. The slow detector stopped fourteen. The tiny one stopped one. So it was much faster, but it had stopped doing the job I needed it for, and I had to drop it.

## 9. The two-dollar experiment

**[Scene: six models line up at a starting line, and their score bars grow at the same time. A gold line marks the score to beat. SigLIP2 rises well past it. The camera then pushes into the crop box, where a bar for "what cropping adds" shrinks from 11 points to 1. The boxes that are no longer needed lift out of the diagram one by one, and what's left closes up into a single short line.]**

So I stopped guessing and set up a proper competition, with six image models, the same photos, and one rule that I wrote down first so I couldn't cheat later: beat CLIP by at least five points, or I'm not switching. The whole thing cost about two dollars.

The winner was SigLIP2, from Google, and it beat CLIP by twenty-four points. A bigger version scored slightly higher, but it needed more than five seconds per photo, and nobody wants to wait that long.

But that wasn't even the best part. With CLIP, all of my careful cropping was worth eleven points. With SigLIP2, it was worth about one, because it could just look at the whole messy photo and understand it. Most of my pipeline was only there to help a weaker model.

So I deleted it all, the detector, the rotation, the crop, and the old classifier. Three networks became one, the GPU became a normal CPU, and forty seconds of waiting became about six.

## 10. Finding the exact watch

**[Scene: the Daytona box opens like a fan into its variants. We return to the 3D space, now with 99 gold reference points. Your photo drops in, and lines reach out to its nearest neighbors, which line up as a ranked list. A GMT-Master near the top gets a low family vote and slides down. For COMEX, three photos step forward wearing name tags, and the tags fall off.]**

Now, telling you "it's a Daytona" is a bit like telling you that I live in California. It's true, but you're not going to find my house. There are 99 variants, and some are so rare that I could never collect enough photos to train on.

So I match them instead. Every variant gets its own point in that same space, the average of the photos I do have, and I measure how close your photo is to all 99. Then the family guess gets a vote. This GMT-Master looks quite similar, but the family layer is almost certain it's not a GMT-Master, so it drops down the list. The family is only a vote now, and no longer a locked door. On the same 31 real photos, the exact variant went from 15 right to 25.

One watch did get special treatment, the Submariner COMEX, which differs from a normal Submariner by some tiny text on the dial. I checked the shop photos labelled COMEX, and every single one was a normal Submariner. I got catfished, by a watch.

## 11. The final test

**[Scene: the finished pipeline, small, at the top. Kevin O'Leary's photo comes in, a heatmap spreads over it, the unsure family bar and the strong variant match combine into the answer. Then Jensen Huang's photo arrives and stops at the first gate. The counter lands on 91%.]**

So let's give it something difficult. This is Kevin O'Leary, holding a watch that looks like somebody dropped it into a bag of Skittles. The family layer is only 39 percent sure that it's a Daytona, but the matching recognizes the rainbow bezel, and together they get it right.

And this is Jensen Huang, who could buy every watch in this video, and is wearing none of them. The model compares every photo with simple sentences first, and here it correctly says there's no watch. It also stops all 35 of those photos now, where the tiny YOLO stopped one.

Overall, it gets the right family on 91 percent of real photos, and 98 percent of the time, it's in the top three.

## 12. Where it still fails

**[Scene: photos the model gets wrong, each beside the watch it was confused with, the camera drifting from pair to pair. A Tudor enters and is handed a Rolex name tag. Then the camera pulls back over every version of the diagram, from the long first chain to the short last one, and the site link writes itself underneath.]**

But I don't want to end on a big number, because a big number is what fooled me in the first place. It still mixes up Datejusts with their own relatives. For some rare families, I only have a handful of test photos, so I honestly can't tell you how good it is. And if you show it another brand, like a Tudor, it won't say "I don't know". It will simply give you the closest Rolex it can find.

What I'm taking away from this is that the biggest improvements didn't come from adding more. They came from testing honestly, and then having the courage to delete my own work.

The website is rolexfinder.onrender.com, and the code is on GitHub. So go and try to break it, and tell me in the comments which watch fooled it. Thank you for watching.

---

## Production notes (not read aloud)

- **Numbers** come from `README.md`. Small on-screen captions keep them honest: 38%, 54% and 66% are on the same 133 photos; 72% and 91% are on other, different sets; the 24-point gap is from the six-model test on identical photos; the 35 of 35 cut-off was checked on those same photos. (`README.md` says 38: three of those do show a watch, so the video leaves them out.)
- **Section 11** describes the new model, so the live site must run it before publishing.
- **Section 12** needs real failures and a Tudor result, run through the new model. Swap the examples if the results differ.
- **Credits in the description:** Jensen Huang photo by Anders Eidesvik, CC BY 4.0. Rights on the Kevin O'Leary frame are unclear, so a claim is possible.
