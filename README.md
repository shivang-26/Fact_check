# Fact-Checking Web App

The goal of this app is simple: to make sure the facts in your documents are actually true before you hit "publish." We built it to act as a second pair of eyes that doesn't just skim your work, but actually goes out and checks the real world to see if your numbers and claims hold up.

### How it actually works

When you drop a PDF into the app, it kicks off a four-step process to verify your information:

#### 1. Finding the "Facts"
First, the app reads through your document and picks out anything that looks like a concrete claim—things like "GDP grew by 3%," "The launch was a failure," or "Company X made $5 billion." It ignores personal opinions and fluff, focusing only on the stuff that can be proven or disproven with data.

#### 2. Doing the Research
Once it has a list of claims, it hits the web. It uses a specialized search engine to look for the most reliable sources it can find, like government reports, official financial statements, and reputable news outlets. It doesn't just look for one source; it tries to get a clear picture of what the current truth is.

#### 3. Comparing the Data (The "Brain" part)
This is where the real work happens. The app doesn't just blindly trust what it finds. It uses a strict set of rules to judge each claim:
- **Is it in the right ballpark?** If your number is within 3% of the real data, we call it "Verified." If it's a bit further off (up to 10%), we flag it as "Inaccurate."
- **Are we comparing apples to apples?** It's smart enough to know that if you're talking about *total* unemployment, it shouldn't be looking at data for just one specific group of people.
- **Is it a myth?** It's trained to spot common internet myths or "zombie facts" that keep getting repeated but aren't actually true.
- **Can we even prove it?** If the web is full of conflicting opinions or if the data just isn't there, the app will be honest and tell you it's "Unverifiable" rather than guessing.

#### 4. The Final Report
In the end, you get a clean, color-coded list. You’ll see exactly what was checked, whether it passed or failed, a plain-English explanation of why, and a link to the source we used so you can check it for yourself.

