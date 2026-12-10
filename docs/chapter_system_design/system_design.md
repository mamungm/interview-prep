---
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  display_name: Python 3
  language: python
  name: python3
---

# System Design Concepts

System design explains how to build an application that keeps working when it grows from a few users to millions of
users. The best way to learn it is to follow one small app as it grows. Every time the app breaks, we add the one
component that fixes that problem.

In this document we follow **Lunch Roulette**, a small app where a team votes on a restaurant and the app picks the
winner. It grows from 10 users to 1,000,000 users.

The concepts are grouped into four parts:

1. Foundations: One Server
2. Growing from 10 Users to a Million
3. Keeping the System Alive When Things Go Wrong
4. Putting It All Together

```{note}
The diagrams in this document are written in Mermaid. To render them in Sphinx, add `sphinxcontrib.mermaid` to the
`extensions` list in `conf.py` and install it with `pip install sphinxcontrib-mermaid`.
```

---

## Part 1: Foundations: One Server

### The Story of Lunch Roulette

Sam builds a small app so his team can vote on where to eat lunch. He runs it on **one server with one database**.
At first, only 10 co-workers use it, and it works perfectly.

```{mermaid}
flowchart LR
    U["10 co-workers<br/>(phones)"] --> S["One Server"]
    S --> D[("One Database")]
```

### Client, Server, Database, and API

A **client** is the side that asks, for example Ben's phone. A **server** is the computer that answers. A
**database** is a program that stores data on disk and finds it again quickly.

When Ben taps *vote*, this happens:

1. The phone sends an **HTTP request** over the internet. This is the same kind of message a browser sends for every
   web page.
2. The server runs Sam's code for that request.
3. The server saves the vote as one row in the database, so it is not lost if the server restarts.
4. The server sends back a **response** with a **status code**. `200 OK` means it worked.

```{mermaid}
sequenceDiagram
    participant C as Client (Ben's phone)
    participant S as Server
    participant D as Database
    C->>S: HTTP request: POST /vote
    S->>D: Save row (Ben, group 42, round 9, pizza)
    D-->>S: Saved
    S-->>C: Response: 200 OK
```

#### API

The server keeps a list of the requests it knows how to answer. This list is called its **API**. An API is simply
the **menu of things you can ask a server to do**.

Lunch Roulette has three items on its menu:

| Request                 | Meaning                                  |
|-------------------------|------------------------------------------|
| `GET /restaurants`      | Ask for the list of restaurants.         |
| `POST /vote`            | Send something new, such as Ben's vote.  |
| `GET /results`          | Ask for the current results.             |

```{mermaid}
flowchart TD
    C["Client"] --> API{"Server API<br/>(the menu)"}
    API --> A["GET /restaurants"]
    API --> B["POST /vote"]
    API --> R["GET /results"]
```

The `votes` table stores one row per vote:

| user | group | round | restaurant |
|------|-------|-------|------------|
| Ben  | 42    | 9     | Pizza      |

### Latency and Throughput

We measure how well the system works with two numbers.

1. **Latency:** how long one request takes, from tap to answer. Here it is about **200 milliseconds**.
2. **Throughput:** how many requests the server can handle each second. Here it is about **500 per second**.

```{mermaid}
flowchart LR
    T["Tap"] -->|"latency = time for one trip<br/>(about 200 ms)"| A["Answer"]
    subgraph Server["Server in one second"]
        direction LR
        R1["request"] --- R2["request"] --- R3["... up to 500"]
    end
    A -.->|"throughput = trips per second<br/>(about 500)"| Server
```

Every tap is one **round trip**: phone, server, database, and back. When an app is in trouble, it shows up first in
these two numbers.

| Metric     | Question it answers                 | Lunch Roulette value |
|------------|-------------------------------------|----------------------|
| Latency    | How long does one request take?     | 200 ms               |
| Throughput | How many requests fit in one second?| 500 per second       |

---

## Part 2: Growing from 10 Users to a Million

### The First Break: One Server Is Not Enough

On Monday Sam shares the app. By Wednesday 500 people use it. On Thursday a food creator posts a video, and by
Friday 10,000 people have signed up. At noon they all open the app at the same time.

The server was built for about 500 requests per second, but thousands arrive. Requests pile up, the CPU reaches
100%, a page that took 200 ms now takes 8 seconds, and some requests get **503 Service Unavailable**. This is the
server's way of saying it is too busy.

```{mermaid}
flowchart LR
    U["Thousands of requests<br/>at noon"] --> S["One Server<br/>CPU 100%"]
    S --> D[("Database")]
    S -.->|"8 seconds or error 503"| U
```

### Scaling Up vs. Scaling Out

There are two ways to handle more load:

1. **Scaling up (vertical scaling):** buy a bigger machine with more CPU and memory.
2. **Scaling out (horizontal scaling):** run copies of the app on several ordinary servers.

```{mermaid}
flowchart LR
    subgraph Up["Scaling up"]
        direction TB
        S1["Small server"] --> S2["BIGGER server"]
    end
    subgraph Out["Scaling out"]
        direction TB
        A1["Server 1"]
        A2["Server 2"]
        A3["Server 3"]
    end
```

Scaling up is easy because no code changes, but it has three limits:

1. A bigger server costs a lot more.
2. Even the biggest machine has a ceiling.
3. If that one machine goes down, the whole app goes down.

| Scaling Up (Vertical)           | Scaling Out (Horizontal)                      |
|---------------------------------|-----------------------------------------------|
| Make one machine bigger.        | Add more ordinary machines.                   |
| No code change needed.          | Needs a load balancer and stateless servers.  |
| Has a hard upper limit.         | Can keep growing by adding servers.           |
| One failure stops everything.   | One failure is survivable.                    |

```{note}
Scaling out needs two things: a **load balancer** to share the requests, and **stateless servers** so that any
server can answer any user.
```

### Load Balancer

When many servers exist, which one should take a request? The **load balancer** sits in front of the servers and
spreads the requests across them.

The simplest rule is **round robin**: the first request goes to server 1, the next to server 2, the next to server
3, and then it starts again.

```{mermaid}
flowchart LR
    U["Users"] --> LB{"Load Balancer"}
    LB -->|"1st, 4th, 7th ..."| S1["Server 1"]
    LB -->|"2nd, 5th, 8th ..."| S2["Server 2"]
    LB -->|"3rd, 6th, 9th ..."| S3["Server 3"]
```

#### Health Checks and Redundancy

What if one server crashes? Round robin would still send it every third request, and every third user would get an
error. So the load balancer also watches its servers. Every few seconds it sends each one a tiny request, called a
**health check**, that simply asks "are you okay?". When a server stops answering, the load balancer stops sending
it traffic.

```{mermaid}
sequenceDiagram
    participant LB as Load Balancer
    participant S1 as Server 1
    participant S2 as Server 2
    participant S3 as Server 3
    LB->>S1: Health check
    S1-->>LB: OK
    LB->>S2: Health check
    Note over S2: Server 2 is down
    LB->>S3: Health check
    S3-->>LB: OK
    Note over LB: Send traffic only to Server 1 and Server 3
```

Keeping more than one of each part, so one can fail without taking the app down, is called **redundancy**.

### Stateless Servers

Ben complains that he keeps getting logged out. This is why:

1. Ben logs in. The server that handles it gives his phone a **ticket** and keeps a note about it in its own memory.
   This note is called a **session**.
2. His next request goes to a different server. That server has never seen the ticket, so it asks him to log in
   again.

```{mermaid}
sequenceDiagram
    participant B as Ben
    participant S1 as Server 1
    participant S2 as Server 2
    B->>S1: Log in
    S1-->>B: Ticket (session saved only in Server 1)
    B->>S2: Vote with ticket
    S2-->>B: Unknown ticket, please log in again
```

The fix sounds backwards: make the servers **stateless**. A stateless server keeps nothing about a user between
requests. The sessions move out of the servers into a **shared store**, usually a small, fast database of its own,
kept apart from the votes.

```{mermaid}
flowchart LR
    U["Users"] --> LB{"Load Balancer"}
    LB --> S1["Server 1<br/>(stateless)"]
    LB --> S2["Server 2<br/>(stateless)"]
    LB --> S3["Server 3<br/>(stateless)"]
    S1 --> SS[("Shared session store")]
    S2 --> SS
    S3 --> SS
    S1 --> D[("Votes database")]
    S2 --> D
    S3 --> D
```

Now any server can answer any request, and the load balancer can send Ben anywhere.

**Key idea:** When one server cannot keep up, scale out with several stateless servers behind a load balancer. The
load balancer spreads the requests and skips the broken servers.

### The Second Break: The Database Is Slow

The servers are calm, but every vote and every page refresh ends up as a question to the one database. Its CPU sits
at 100% and a page takes three seconds. The database does two wasteful things:

1. It **searches** through too much data.
2. It **repeats** the same work again and again.

We fix them with two ideas: an **index** and a **cache**.

```{mermaid}
flowchart LR
    S["Servers"] -->|"thousands of questions<br/>per second"| D[("One Database<br/>CPU 100%")]
    D --> W1["Waste 1: reads every row to search"]
    D --> W2["Waste 2: repeats the same count"]
```

### Index

The `votes` table now has about a million rows, with all groups mixed together. To find the votes of group 42, the
database has no shortcut, so it reads **every row** and checks each one. This is called a **full table scan**, and it
takes about two seconds.

An **index** is a sorted list of one column's values, and each value points straight to its rows. It works like the
index at the back of a book: nobody reads every page to find one word.

The database stores the index as a tree called a **B-tree**. Each step down the tree skips most of the remaining
rows, so it can find group 42 in about three steps instead of a million.

```{mermaid}
flowchart TD
    R["Root: groups 1 to 1,000,000"] --> A["1 to 300,000"]
    R --> B["300,001 to 700,000"]
    R --> C["700,001 to 1,000,000"]
    A --> A1["... leaf pages"]
    B --> B1["... leaf pages"]
    C --> C1["... leaf pages"]
    A1 --> ROW["Pointer to the rows of group 42"]
```

The index is created with one line of SQL:

```sql
CREATE INDEX idx_votes_group ON votes (group_id);
```

| Without Index                   | With Index                               |
|---------------------------------|------------------------------------------|
| Full table scan of 1M rows.     | B-tree lookup in about 3 steps.          |
| About 2 seconds per search.     | About 4 milliseconds per search.         |
| No extra space or write cost.   | Uses extra space and slows each write.   |

The speed-up is about 500 times. The trade-off is small: every new vote must also update the index, and the index
takes space.

### Cache

The second waste is repetition. The food creator's group has 5,000 people watching its results page. Each page asks
again every second: "How many votes does Pizza Palace have?" So the database counts the same votes 5,000 times per
second, and the answer is always the same.

A **cache** is a second small, fast store that keeps answers we have already worked out. A common choice is
**Redis**, which keeps everything in memory, so it never waits for a disk. The cache is separate from the shared
session store.

#### Cache-Aside Pattern

The server checks the cache first.

1. **Cache hit:** the answer is in the cache, and it goes straight back to the user.
2. **Cache miss:** the answer is not in the cache. The server asks the database, then writes the answer into the
   cache for next time.

```{mermaid}
flowchart TD
    S["Server needs Pizza's vote count"] --> C{"In cache?"}
    C -->|"Yes: cache hit"| R["Return the answer (fast)"]
    C -->|"No: cache miss"| D[("Ask the database")]
    D --> W["Write the answer into the cache"]
    W --> R
```

```{mermaid}
flowchart LR
    U["5,000 requests<br/>per second"] --> S["Servers"]
    S -->|"most requests stop here"| RC[("Redis cache")]
    S -->|"only a few misses"| D[("Database<br/>now cool")]
```

#### Stale Data, Cache Invalidation, and TTL

There is a new problem. Ben votes for Sushi. The database now says Sushi has 31 votes, but the cache still says 30,
because nothing told it the answer changed. An old answer that is still served after the data changed is called
**stale data**.

```{mermaid}
sequenceDiagram
    participant B as Ben
    participant S as Server
    participant C as Cache
    participant D as Database
    B->>S: Vote for Sushi
    S->>D: Save vote (count becomes 31)
    Note over C: Cache still says 30 (stale)
    S-->>B: OK
```

There are two common fixes:

1. **Cache invalidation:** when a vote comes in, the server deletes that count from the cache. The next request is
   a miss and fetches the fresh value, 31.
2. **TTL (time to live):** every cached answer gets an expiry time, for example 5 seconds. Even if a delete is lost,
   the answer can be wrong for only a few seconds.

| Fix                    | How it works                                | Protects against                   |
|------------------------|---------------------------------------------|------------------------------------|
| Cache invalidation     | Delete or update the cache on every change. | Stale data after a known change.   |
| TTL                    | Every cached answer expires automatically.  | A lost or missed delete.           |

```{note}
A famous saying among programmers, credited to Phil Karlton, is: "There are only two hard things in computer
science: cache invalidation and naming things."
```

### The Third Break: One Database Is Not Enough

Lunch Roulette now has a million users. The cache handles most **reads** (requests that only look at data), but the
remaining requests are still too many for one database. Worse, that database is the **only copy** of everything.
One night at 3 a.m. its disk fails, and every vote, group, and user is gone until Sam restores it.

We need two ideas: **replicas** (copies of the data) and **sharding** (splitting the data).

### Replication

One database is the **primary**. Every **write**, which is any request that changes data, goes to the primary. The
primary sends each change to two or more copies called **read replicas**, and the servers spread their reads across
the replicas.

```{mermaid}
flowchart TD
    S["Servers"] -->|"writes"| P[("Primary")]
    S -->|"reads"| R1[("Replica 1")]
    S -->|"reads"| R2[("Replica 2")]
    P -->|"copies each change"| R1
    P -->|"copies each change"| R2
```

Replication gives us two benefits: more **read capacity**, and **redundancy** for the data, because there is always
a spare copy that is nearly up to date.

#### Failover

If the primary dies, a replica is promoted to be the new primary automatically. This is called **failover**. So the
next time a disk fails at 3 a.m., a replica takes over and Sam sleeps through it.

```{mermaid}
flowchart LR
    subgraph Before
        P1[("Primary")] --> RA[("Replica A")]
        P1 --> RB[("Replica B")]
    end
    subgraph After["After failover"]
        PX[("Primary (dead)")]
        RA2[("Replica A<br/>new primary")] --> RB2[("Replica B")]
    end
    Before --> After
```

#### Replication Lag, Eventual Consistency, and Read Your Writes

Copying takes time. Ben votes for pizza. The write lands on the primary, and his page reloads immediately, reading
from a replica. The copy has not arrived yet, so his vote is missing, and Ben thinks it failed.

This delay is called **replication lag**. It is usually a fraction of a second, and the copies always catch up, so
we say replicas are **eventually consistent**.

```{mermaid}
sequenceDiagram
    participant B as Ben
    participant P as Primary
    participant R as Replica
    B->>P: Write vote (pizza)
    P-->>B: OK
    B->>R: Read my votes
    R-->>B: No pizza yet (lag)
    P->>R: Copy arrives a moment later
```

The usual fix is **read your writes**: right after you write something, read it back from the primary, so you
always see your own changes.

| Concept              | Meaning                                                             |
|----------------------|---------------------------------------------------------------------|
| Replication lag      | The delay before a change reaches a replica.                        |
| Eventual consistency | Replicas may be briefly behind, but they always catch up.           |
| Read your writes     | After you write, read from the primary so you see your own change.  |

### Sharding

Now the noon rush grows again, and the trouble is **writes**. Every vote goes through one primary, and each vote
takes three seconds to save. More replicas do not help, because each replica must copy every vote, and every vote
still goes through the one primary.

**Replicas can share the reads, but they cannot share the writes.** So instead of copying the data, we **split** it.

Each piece is called a **shard**. A shard is a separate database with its own primary and replicas. A small
**router** in front picks the shard with a simple rule:

> shard = group number % number of shards (the remainder of the division)

With four shards, the remainder is always 0, 1, 2, or 3. Group 42 divided by 4 is 10 with remainder 2, so group 42
lives on shard 2.

```{mermaid}
flowchart TD
    S["Servers"] --> RT{"Shard router<br/>group % 4"}
    RT -->|"remainder 0"| SH0[("Shard 0")]
    RT -->|"remainder 1"| SH1[("Shard 1")]
    RT -->|"remainder 2: group 42"| SH2[("Shard 2")]
    RT -->|"remainder 3"| SH3[("Shard 3")]
```

The value we split by, here the group number, is called the **shard key**. We split by group because a results page
needs only one group's votes, so it asks just one shard. Now the writes are spread across four primaries, and a vote
takes 200 ms again instead of three seconds.

```java
public class ShardRouter {
    private final int shardCount;

    public ShardRouter(int shardCount) {
        this.shardCount = shardCount;
    }

    public int shardFor(long groupId) {
        return (int) (groupId % shardCount);
    }

    public static void main(String[] args) {
        ShardRouter router = new ShardRouter(4);
        System.out.println("Group 42 -> shard " + router.shardFor(42));
    }
}
```

```text
Group 42 -> shard 2
```

#### Hotspot and Splitting a Hot Key

The food creator's group (group 6) now has 200,000 members. Group 6 divided by 4 leaves 2, so **every one of their
votes lands on shard 2**. Shard 2 runs at full load while the other three sit idle. This is called a **hotspot**.

```{mermaid}
flowchart LR
    G6["Group 6<br/>200,000 members"] ==>|"all votes"| SH2[("Shard 2<br/>overloaded")]
    SH0[("Shard 0<br/>idle")]
    SH1[("Shard 1<br/>idle")]
    SH3[("Shard 3<br/>idle")]
```

The usual fix is **splitting a hot key**. For group 6 only, the router divides each **member's ID** by 4 instead, so
its votes spread across all four shards.

```{mermaid}
flowchart LR
    G6["Group 6 votes"] --> RT{"Router<br/>member ID % 4"}
    RT --> A[("Shard 0")]
    RT --> B[("Shard 1")]
    RT --> C[("Shard 2")]
    RT --> D[("Shard 3")]
```

The cost is that counting group 6's votes now means asking every shard and adding up the pieces. So that total is
kept in the **cache**, which answers everyone who is watching.

#### Resharding

As the app keeps growing, the four shards fill up, so we add a fifth. Moving data onto a new set of shards is called
**resharding**. With the remainder rule, most of the data must move.

Example: group 6 had remainder 2 with 4 shards, so it lived on shard 2. With 5 shards, 6 % 5 = 1, so it now belongs
on shard 1 and must move.

The pattern repeats every 20 groups, because 20 is the first number that both 4 and 5 divide evenly. Out of groups
0 to 19, only groups 0, 1, 2, and 3 keep their shard.

| Group | % 4 | % 5 | Moves?  |
|-------|-----|-----|---------|
| 0     | 0   | 0   | No      |
| 1     | 1   | 1   | No      |
| 2     | 2   | 2   | No      |
| 3     | 3   | 3   | No      |
| 4     | 0   | 4   | Yes     |
| 5     | 1   | 0   | Yes     |
| 6     | 2   | 1   | Yes     |
| 7     | 3   | 2   | Yes     |
| 8 to 19 | ... | ... | Yes (all) |

That is 16 of every 20 groups, so **about 80% of the data moves**.

```{mermaid}
pie title Data moved when going from 4 to 5 shards (remainder rule)
    "Stays on its shard" : 20
    "Must move" : 80
```

#### Consistent Hashing

A cleverer rule called **consistent hashing** moves far less data. Imagine a ring, like a clock face:

1. A **hash** (a scramble of the group's number) gives each group a fixed spot on the ring. This spot does not depend
   on the number of shards, so it never moves.
2. Each shard also has spots on the ring.
3. A group belongs to the **next shard clockwise** from its spot.
4. To keep the slices fair, each shard sits at **several spots** around the ring.

```{mermaid}
flowchart LR
    G42(["Group 42"]) --> S2["Shard 2 spot"]
    S2 --> G9(["Group 9"])
    G9 --> S3["Shard 3 spot"]
    S3 --> G77(["Group 77"])
    G77 --> S1["Shard 1 spot"]
    S1 --> G15(["Group 15"])
    G15 --> S2b["Shard 2 spot (another)"]
    S2b -.->|"ring closes"| G42
```

When we add a fifth shard, its spots take a small slice from several neighbors, while every other group stays where
it was. The new shard gets about its fair share, so **about one fifth of the data moves** on average, instead of 80%.

| Remainder Rule (`% shards`)       | Consistent Hashing                           |
|-----------------------------------|----------------------------------------------|
| Very simple to understand.        | Slightly more complex.                       |
| Adding a shard moves about 80%.   | Adding a shard moves about 1 / (new shards). |
| Good for a fixed number of shards.| Good for clusters that keep growing.         |

**Key idea:** Replicas copy the data, so we can **read more and survive a crash**. Shards split the data, so we can
**store and write more**.

```{mermaid}
flowchart LR
    subgraph Rep["Replicas: same data, many copies"]
        direction TB
        P1[("Primary")] --> R1[("Copy")]
        P1 --> R2[("Copy")]
    end
    subgraph Sh["Shards: different data on each machine"]
        direction TB
        X1[("Groups A")]
        X2[("Groups B")]
        X3[("Groups C")]
    end
```

### The Fourth Break: Big Photos and Faraway Users

Sam adds photos so people can share what they ate. Each photo is about 5 MB, and they go straight into the database
next to the votes. Soon the database is mostly photos, backups take hours, and the servers spend their time pushing
big files instead of answering requests. Then an email arrives from Tokyo: "Your app takes 12 seconds to load."

There are two fixes, one for each problem: **object storage** and a **CDN**.

### Object Storage

**Object storage** is a service made just for files, such as Amazon S3. It stores huge numbers of files cheaply and
safely, and hands out each one by its own web address. A file plus a little information about it is called an
**object**.

The phone uploads each photo straight to object storage, together with a small preview (about 100 KB). The database
keeps only short **links** to both. Pages show the previews, and the full photo loads only when the user taps it.

```{mermaid}
flowchart LR
    P["Phone"] -->|"upload photo + preview"| OS[("Object storage<br/>e.g. Amazon S3")]
    P -->|"vote + links"| S["Server"]
    S --> D[("Database<br/>votes and links only")]
```

| Before                              | After                                         |
|-------------------------------------|-----------------------------------------------|
| Photos stored in the database.      | Photos stored in object storage.              |
| Backups take hours.                 | Database stays small, backups are fast.       |
| Servers push big files.             | Servers only answer requests.                 |

Each kind of data now lives in the store built for it.

### Content Delivery Network (CDN)

Object storage keeps the photos in one place, for example near New York, which is on the other side of the planet
from Tokyo. Distance costs time, because every request must cross the ocean and come back. A message from the United
States to Europe and back takes about 150 ms, and Tokyo is even farther. A page with 50 previews needs many trips,
so Tokyo waits 12 seconds.

A **CDN** is our cache idea again, but moved next to the users. It is a set of servers spread around the world,
called **edge servers**, that keep copies of files.

1. The first person in Tokyo asks for a photo. The Tokyo edge does not have it yet. This is a **cache miss**.
2. The edge fetches the photo from the **origin**, the original copy in New York, and keeps a copy.
3. Everyone in Tokyo after that gets the photo from the edge next door.

```{mermaid}
sequenceDiagram
    participant T1 as Tokyo user 1
    participant T2 as Tokyo user 2
    participant E as Tokyo edge server
    participant O as Origin (New York)
    T1->>E: Get photo
    E->>O: Cache miss, fetch photo
    O-->>E: Photo
    E-->>T1: Photo (slow, only once)
    T2->>E: Get photo
    E-->>T2: Photo (fast, from next door)
```

The 12-second page in Tokyo now loads in about one second.

#### What a CDN Can and Cannot Cache

A CDN only helps with files that are **identical for every user**, such as photos and the scripts that draw the
page. Votes and live counts change every second, and personal data differs from person to person, so an edge cannot
keep one copy for everyone.

| Served from the CDN edge           | Served from the servers                  |
|------------------------------------|------------------------------------------|
| Photos and previews                | Votes                                    |
| Scripts and styles                 | Live counts                              |
| Other files that never change      | Anything personal to one user            |

```{mermaid}
flowchart LR
    U["User in Tokyo"] -->|"photos, scripts"| E["CDN edge (nearby)"]
    E -.->|"only on a miss"| O[("Object storage<br/>origin")]
    U -->|"votes, live counts,<br/>personal data"| S["Servers (far away)"]
```

**Key idea:** Big files live in object storage and reach users from an edge nearby. Votes, live counts, and anything
personal still make the long trip to the servers.

---

## Part 3: Keeping the System Alive When Things Go Wrong

The app can now grow. Next we make sure it survives failures. We look at five problems: slow work, repeated
requests, floods of bots, broken parts, and not knowing what is happening.

### Message Queue

Sam adds a popular feature: when voting ends, **notify everyone in the group**. The creator's group has 200,000
members. When the creator closes the vote, the server tries to send 200,000 notifications **before it answers**.
That takes minutes. The creator's phone spins, the request times out, and the creator taps again, so everything
starts over. The first members on the list are now told twice.

The fix is to split the job in two: what the user **must wait for**, and what can **happen later**. We need three
pieces:

1. A **message queue**
2. **Workers** that take jobs from the queue
3. **Retries** for jobs that fail

A message queue is a **to-do list that machines share**. When the vote closes, the server drops one message on the
queue ("voting ended for group 6") and answers right away. The creator waits a fraction of a second instead of
minutes.

On the other side, worker servers take messages off the queue and do the slow part in the background. The server
that adds messages is the **producer**, and the workers are **consumers**. When the queue grows, we just add more
workers.

```{mermaid}
flowchart LR
    C["Creator closes vote"] --> S["Server<br/>(producer)"]
    S -->|"1 message: voting ended"| Q[["Message queue"]]
    S -->|"fast answer"| C
    Q --> W1["Worker 1<br/>(consumer)"]
    Q --> W2["Worker 2<br/>(consumer)"]
    Q --> W3["Worker 3<br/>(consumer)"]
    W1 --> N["200,000 notifications"]
    W2 --> N
    W3 --> N
```

#### Retries, At-Least-Once Delivery, and Dead Letter Queue

Workers can fail too. If a worker crashes halfway through a job, it never confirms that the job is done. So the
queue hands the message to another worker, which tries again. The members the first worker already reached can be
told twice.

This is why queues usually deliver a message **at least once**, and sometimes more than once.

A message that fails every time, for example a notification for a phone that no longer exists, is set aside after a
few tries in a separate queue called a **dead letter queue (DLQ)**. A person can look at it later, and it does not
block everything behind it.

```{mermaid}
flowchart TD
    Q[["Queue"]] --> W["Worker takes a message"]
    W --> OK{"Done and confirmed?"}
    OK -->|"Yes"| D["Message removed"]
    OK -->|"No: crash or error"| R{"Tried a few times?"}
    R -->|"No"| Q
    R -->|"Yes"| DLQ[["Dead letter queue<br/>(a person checks it)"]]
```

| Term                 | Meaning                                                       |
|----------------------|---------------------------------------------------------------|
| Producer             | The server that adds messages to the queue.                   |
| Consumer / Worker    | A server that takes messages and does the work.               |
| At-least-once        | A message is delivered one or more times, never zero.         |
| Dead letter queue    | A side queue for messages that keep failing.                  |

**Key idea:** If the user does not need to wait for it, put it on a queue and let workers do it in the background.

### Idempotency

Ben is on a train and votes for pizza. The request reaches the server and the vote is saved. But the train enters a
tunnel, and the answer never reaches his phone. After a few seconds the phone gives up and shows an error. So Ben
taps again, and again, and again. Now pizza has four votes from Ben.

When the phone gets no answer, it cannot know what happened. Maybe the request never arrived, maybe the server
crashed halfway, or maybe it worked and only the answer was lost. **Retrying is the right move**, but a retry can do
the work twice.

```{mermaid}
sequenceDiagram
    participant B as Ben's phone
    participant S as Server
    B->>S: Vote pizza
    S-->>S: Vote saved
    S--xB: Answer lost in tunnel
    B->>S: Retry vote pizza
    S-->>S: Saved again (duplicate)
```

We want the vote to be **idempotent**. Idempotent means that **doing something twice has the same effect as doing
it once**. We use two tools:

1. A **unique constraint** in the database, so a repeat cannot add another vote.
2. An **idempotency key** on every request, so a repeat gets back the first answer.

#### Tool 1: Unique Constraint and Upsert

So far Ben's phone sends the vote as a `POST`, which adds something new each time. Instead, we store the vote as a
**setting**: "Ben's choice for this round", replacing any earlier choice. On the web, a request that sets a value
like this is a `PUT`. Each person gets one vote per round, and a round is one lunch decision.

The first SQL line adds a **unique constraint**, a rule that the database itself enforces: no two rows may share the
same user and round. The second statement saves the vote with an **upsert** (insert or update): add the row if it is
missing, and if it already exists, update the restaurant instead.

```sql
ALTER TABLE votes
    ADD CONSTRAINT one_vote_per_round UNIQUE (user_id, round_id);

INSERT INTO votes (user_id, round_id, restaurant)
VALUES (:user_id, :round_id, :restaurant)
ON CONFLICT (user_id, round_id)
DO UPDATE SET restaurant = EXCLUDED.restaurant;
```

Now sending pizza once or four times still leaves **one row** that says pizza. If Ben changes his mind to sushi, the
same row changes in place.

```{mermaid}
flowchart LR
    V1["Vote pizza"] --> U{"Row for Ben, round 9<br/>already exists?"}
    V2["Vote pizza (retry)"] --> U
    U -->|"No"| I["Insert row"]
    U -->|"Yes"| UP["Update the same row"]
    I --> ROW[("One row: Ben, round 9, pizza")]
    UP --> ROW
```

#### Tool 2: Idempotency Key

The next day Ben votes at the last second, just before the round closes. His vote is saved, the answer is lost in a
tunnel, and a few seconds later his phone retries. By then the round has closed, so the server answers "Voting is
closed". The vote counted, but Ben's phone shows an error. The server treated the retry as a brand new vote and had
no way to know it was the vote it had saved five seconds earlier.

So every vote also carries an **idempotency key**: one random ID made by the phone for that vote. Every send of that
vote, whether a retry or another tap, carries the same key.

1. The first time a server handles a key, it saves its answer ("vote counted") in the **shared store**. This is the
   same store that holds the sessions, so any server can find it.
2. When the key comes back, the server **skips the work** and sends back the first answer.

```{mermaid}
sequenceDiagram
    participant B as Ben's phone
    participant S as Server
    participant K as Shared store
    B->>S: Vote pizza, key = abc123
    S->>K: Have I seen abc123?
    K-->>S: No
    S-->>S: Save vote
    S->>K: Store answer "vote counted" for abc123
    S--xB: Answer lost in tunnel
    B->>S: Retry, key = abc123
    S->>K: Have I seen abc123?
    K-->>S: Yes, answer = "vote counted"
    S-->>B: "vote counted" (no new work)
```

Keys matter even more for **payments**, because every payment is something new, with no earlier row to replace. If
Ben pays $12 for a lunch order and the answer is lost, then without a key the retry charges his card again ($24 for
one lunch). With a key, the retry gets back the first answer, and he pays $12. Payment companies like Stripe work
this way.

#### Idempotency for Queue Workers

Queue workers need this too, because a message can arrive more than once. When a worker splits group 6's message into
notifications, it builds each notification's ID **from what it is**: the round plus the member, for example
`round-12-member-1002`. It does not make up a random ID, because a random ID would be different the second time.

Before sending, the worker checks the list of IDs already sent (kept in the shared store). If the ID is already
there, it skips it. So even when the message arrives twice, each member gets one notification.

```{mermaid}
flowchart TD
    M["Message: voting ended, group 6"] --> SP["Worker splits into notifications"]
    SP --> ID["Build ID: round-12-member-1002"]
    ID --> CH{"ID already in the<br/>sent list?"}
    CH -->|"Yes"| SK["Skip"]
    CH -->|"No"| SD["Send notification and add ID to the list"]
```

#### Which Tool Do We Use When?

| Situation                                         | Tool to use                                         | Example                |
|---------------------------------------------------|-----------------------------------------------------|------------------------|
| The action can be stored as a setting.            | Upsert with a unique constraint.                    | Voting                 |
| Every action is something new.                    | A random idempotency key from the client.           | Payments               |
| One message turns into many.                      | Build each ID from what it is (round + member).     | Notifications          |

The web's own request methods follow the same idea: a `PUT` or a `DELETE` is idempotent, but a `POST` is not
guaranteed to be.

**Key idea:** On a network, retries are normal and duplicates will happen. We make every action safe to repeat, with
an upsert where we can and a key where we cannot.

### Rate Limiting

One morning the app is crawling. Someone wrote a script, a **bot**, that taps vote for pizza 10,000 times per
second. The unique constraint already holds the bot to one vote per round, so pizza gains nothing. But every request
still costs server time: a key check and a trip to the database. Real people's votes wait in line behind the bot,
for six seconds each.

We cannot stop the bot from tapping, but we can stop **counting every tap**. Adding servers would only mean paying
for the bot. The fix is a **rate limit**, a cap on how many votes each user can send.

#### Token Bucket

We use a **token bucket**, the kind that Amazon API Gateway uses.

1. Each user gets a bucket that holds **10 tokens**.
2. The bucket refills at **1 token per second**.
3. Every vote spends one token. Loading a page spends none.
4. If the bucket is empty, the request is rejected with **429 Too Many Requests**, which means "slow down".

```{mermaid}
flowchart TD
    R["Vote request arrives"] --> T{"Token in the bucket?"}
    T -->|"Yes"| SP["Spend 1 token and pass the request on"]
    T -->|"No"| E["Reject with 429 Too Many Requests"]
    RF["Refill: +1 token per second<br/>(maximum 10)"] -.-> T
```

A person who votes normally never runs out of tokens. The bot empties its bucket in a blink: in its first second 10
votes get through and the other 9,990 are turned away. After that it gets one vote per second, and Ben's vote goes
straight through again. So the bucket allows a **short burst** but caps the **average**.

```java
public class TokenBucket {
    private final int capacity;
    private final double refillPerSecond;
    private double tokens;
    private long lastRefillNanos;

    public TokenBucket(int capacity, double refillPerSecond) {
        this.capacity = capacity;
        this.refillPerSecond = refillPerSecond;
        this.tokens = capacity;
        this.lastRefillNanos = System.nanoTime();
    }

    public synchronized boolean tryAcquire() {
        refill();
        if (tokens >= 1) {
            tokens -= 1;
            return true;     // request allowed
        }
        return false;        // request rejected (429)
    }

    private void refill() {
        long now = System.nanoTime();
        double seconds = (now - lastRefillNanos) / 1_000_000_000.0;
        tokens = Math.min(capacity, tokens + seconds * refillPerSecond);
        lastRefillNanos = now;
    }

    public static void main(String[] args) {
        TokenBucket bucket = new TokenBucket(10, 1);
        int allowed = 0;
        for (int i = 0; i < 10_000; i++) {
            if (bucket.tryAcquire()) allowed++;
        }
        System.out.println("Allowed in the first burst: " + allowed);
    }
}
```

```text
Allowed in the first burst: 10
```

We put this check in a **rate limiter** in front of the load balancer. It is the first thing every request meets, so
the bot's extra votes are stopped before any real work happens.

```{mermaid}
flowchart LR
    U["Users and bots"] --> RL{"Rate limiter<br/>token bucket"}
    RL -->|"allowed"| LB{"Load balancer"}
    RL -.->|"rejected: 429"| U
    LB --> S["Servers"]
```

**Key idea:** Limit each user's rate before anything else runs, so one heavy user cannot crowd out everyone else.

### Microservices and Cascading Failure

By now Sam has a small team, and a second team works on restaurant details: menus, ratings, and opening hours. With
two teams changing one app, they kept getting in each other's way. So they moved those details into a separate
program, a **restaurant service**. Splitting one app into separate services like this is called **microservices**.
The servers call the restaurant service over the network for every page that shows restaurants, while the user
waits.

Then one day at noon, the restaurant service does not crash. It just gets **slow**, taking 30 seconds to answer.

A server can only work on a handful of requests at once. These are its **request slots**, and while a request waits,
it holds a slot. Normally it gives the slot back in a fraction of a second, but now each request holds it for 30
seconds. Soon every slot is full, and even **votes**, which need no restaurant details, cannot get through.

One slow part has taken down the whole app. This is called a **cascading failure**.

```{mermaid}
flowchart LR
    U["Users"] --> S["Server<br/>all request slots full"]
    S -->|"waits 30 s"| RS["Restaurant service<br/>(slow)"]
    S -.->|"votes also blocked"| U
```

We fix it with four ideas:

1. **Timeouts**, so we stop waiting.
2. **Retries with backoff**, so we try again gently.
3. A **circuit breaker**, so we stop calling a broken part.
4. **Monitoring**, so we see trouble before users do.

### Timeouts

First rule: **never wait forever**. Sam adds a timeout. If the restaurant service has not answered in one second, give
up and free the slot.

```{mermaid}
sequenceDiagram
    participant S as Server
    participant R as Restaurant service
    S->>R: Get menu
    Note over S,R: Wait at most 1 second
    R--xS: No answer in time
    S-->>S: Give up and free the request slot
```

### Retries with Exponential Backoff and Jitter

After a timeout, every request retries the instant it fails. All of them timed out together, so thousands of calls
hit the restaurant service at once. It slows down even more, and the slots fill right back up. This is called a
**retry storm**.

The fix is to **wait before each retry, and wait longer each time**: one second, then two, then four. This is
**exponential backoff**, and it gives a struggling service more and more room to recover. We also add a little
randomness to each wait, called **jitter**, so the waiting requests do not all retry at the same moment. Amazon's
guidance on retries recommends exactly this.

Two more rules apply:

1. **Give up after a few tries.**
2. **Only retry what is safe to repeat.** Asking for a menu again is harmless. A vote retry is safe only because
   each vote carries its idempotency key.

```{mermaid}
flowchart LR
    A1["Try 1<br/>fails"] -->|"wait about 1 s"| A2["Try 2<br/>fails"]
    A2 -->|"wait about 2 s"| A3["Try 3<br/>fails"]
    A3 -->|"wait about 4 s"| A4["Try 4<br/>fails"]
    A4 --> G["Give up"]
```

| Without backoff                          | With backoff and jitter                         |
|------------------------------------------|-------------------------------------------------|
| All retries arrive at the same moment.   | Retries are spread out over time.               |
| The service never gets room to recover.  | The service gets more time after each failure.  |
| Causes a retry storm.                    | Prevents a retry storm.                         |

```java
import java.util.Random;

public class RetryWithBackoff {
    private static final Random RANDOM = new Random();

    interface Call<T> { T run() throws Exception; }

    static <T> T retry(Call<T> call, int maxTries) throws Exception {
        long waitMillis = 1000;                       // 1 s, then 2 s, then 4 s
        for (int attempt = 1; ; attempt++) {
            try {
                return call.run();
            } catch (Exception e) {
                if (attempt == maxTries) throw e;     // give up after a few tries
                long jitter = RANDOM.nextInt(250);    // a little randomness
                Thread.sleep(waitMillis + jitter);
                waitMillis *= 2;                      // wait longer each time
            }
        }
    }

    public static void main(String[] args) throws Exception {
        int[] calls = {0};
        String result = retry(() -> {
            if (++calls[0] < 3) throw new RuntimeException("restaurant service is slow");
            return "menu loaded";
        }, 4);
        System.out.println(result + " after " + calls[0] + " tries");
    }
}
```

```text
menu loaded after 3 tries
```

### Circuit Breaker

Say the restaurant service is truly down. Every page still tries four times, one second each, with waits of 1, 2,
and 4 seconds in between. That is 4 seconds of trying plus 7 seconds of waiting: **eleven seconds** for a service
that will not answer.

A **circuit breaker** stops that. It is named after the breaker in your home's fuse box: when something goes wrong
on a wire, it trips open and cuts the power.

In Lunch Roulette, the breaker **trips open after five failures in a row**. For the next 30 seconds, calls to the
restaurant service **fail instantly**. The page shows gray boxes where the menus and ratings would be, and votes keep
working. This is called **graceful degradation**.

A home breaker stays off until someone flips it back on, but this one checks by itself. When the 30 seconds are up,
it lets **one test call** through. This testing state is called **half-open**.

1. If the test call works, the breaker **closes** and the menus and ratings come back.
2. If it fails, the breaker stays **open** for another 30 seconds.

```{mermaid}
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: 5 failures in a row
    Open --> HalfOpen: after 30 seconds
    HalfOpen --> Closed: test call works
    HalfOpen --> Open: test call fails
```

| State     | What happens                                           | Result for the user                    |
|-----------|--------------------------------------------------------|----------------------------------------|
| Closed    | Calls go through normally.                             | Menus and ratings are shown.           |
| Open      | Calls fail instantly, with no waiting.                 | Gray boxes, but votes still work.      |
| Half-open | One test call is allowed through.                      | Depends on the test call.              |

```{mermaid}
flowchart LR
    S["Server"] --> CB{"Circuit breaker"}
    CB -->|"closed"| RS["Restaurant service"]
    CB -.->|"open: fail instantly"| FB["Fallback: gray boxes"]
    S --> V["Votes keep working"]
```

### Monitoring

So far Sam's monitoring system has been his users: something breaks, and his phone fills with angry messages. We can
do better by watching the app ourselves. This is called **monitoring**. If Sam had been watching how long the
restaurant service took, he would have seen it climb to 30 seconds before the first angry message.

Teams watch numbers called **metrics**. Google's book on running large systems, *Site Reliability Engineering* (the
SRE book), picks four that matter most, called the **four golden signals**.

| Signal     | Meaning                                                              | Link to what we learned                     |
|------------|----------------------------------------------------------------------|---------------------------------------------|
| Latency    | How long one request takes.                                          | The stopwatch from Part 1.                  |
| Traffic    | How many requests arrive each second.                                | Must stay under our throughput.             |
| Errors     | How many requests fail.                                              | For example 503 and 429 responses.          |
| Saturation | How full a machine is, such as how many request slots are taken.     | Full slots led to the cascading failure.    |

```{mermaid}
flowchart TD
    G["Four golden signals"] --> L["Latency<br/>how long?"]
    G --> T["Traffic<br/>how many?"]
    G --> E["Errors<br/>how many fail?"]
    G --> SA["Saturation<br/>how full?"]
```

#### Logs and Traces

Signals tell Sam **when** something is wrong. To see **what** went wrong, teams also keep:

1. **Logs:** a running list of what happened, one line per event. For example, one line says that at noon the menus
   took 30 seconds.
2. **Traces:** they follow one request as it crosses each service, timing every step. The trace of one slow page has
   one long step, and it points straight at the restaurant service.

```{mermaid}
flowchart LR
    M["Metrics<br/>something is wrong"] --> LG["Logs<br/>what happened"]
    LG --> TR["Traces<br/>where in the request"]
```

```{mermaid}
gantt
    title Trace of one slow page (seconds)
    dateFormat  X
    axisFormat  %s
    section Request
    Load balancer        :0, 1
    Server work          :1, 2
    Restaurant service   :2, 30
    Database             :30, 31
```

#### Percentiles and P99

Say most pages take 200 ms, but two in every hundred take 5 seconds, and one of those is Ben's. Those two slow pages
pull the average up only to about 300 ms, which looks fine on a dashboard.

So teams also watch the **99th percentile (P99)**: the time that 99 out of 100 requests finish within. If you line
the pages up from fastest to slowest, the 99th one is already one of the slow pages, so the P99 here is **5
seconds**. With a million users, that is thousands of real people waiting 5 seconds.

| Metric   | Value in this example | What it tells us                           |
|----------|-----------------------|--------------------------------------------|
| Average  | About 300 ms          | Looks fine, hides the slow pages.          |
| P99      | 5 seconds             | Shows what the slowest 1% of users feel.   |

```{mermaid}
flowchart LR
    A["98 pages<br/>200 ms each"] --> AVG["Average: about 300 ms<br/>looks healthy"]
    B["2 pages<br/>5,000 ms each"] --> AVG
    B --> P["P99: 5 seconds<br/>shows the problem"]
```

**Key idea:** Expect parts to fail. Use timeouts, back off, trip a breaker, and watch the signals, so one broken part
cannot take down the rest.

---

## Part 4: Putting It All Together

### Every Box Has a Reason

Here is where Lunch Roulette ended up. Each component exists because something broke earlier.

| Problem                                      | Component that fixes it                  |
|----------------------------------------------|------------------------------------------|
| One server is too busy (503 errors).         | Load balancer and stateless servers.     |
| Ben keeps getting logged out.                | Shared session store.                    |
| The database searches too slowly.            | Index.                                   |
| The database repeats the same work.          | Cache (Redis).                           |
| The database is the only copy.               | Replicas and failover.                   |
| One primary cannot handle all writes.        | Shards.                                  |
| Photos fill the database.                    | Object storage.                          |
| Tokyo waits 12 seconds.                      | CDN.                                     |
| 200,000 notifications block a request.       | Message queue and workers.               |
| A retry counts a vote twice.                 | Upsert and idempotency keys.             |
| A bot floods the app.                        | Rate limiter (token bucket).             |
| One slow service takes down everything.      | Timeout, backoff, circuit breaker.       |
| Users find the problems before Sam does.     | Monitoring (signals, logs, traces).      |

### The Final Architecture

```{mermaid}
flowchart TD
    U["Users (phones)"] --> CDN["CDN edge<br/>photos and scripts"]
    CDN -.->|"miss"| OS[("Object storage")]
    U --> RL{"Rate limiter"}
    RL --> LB{"Load balancer"}
    LB --> S1["Stateless server 1"]
    LB --> S2["Stateless server 2"]
    LB --> S3["Stateless server 3"]
    S1 & S2 & S3 --> SS[("Shared store<br/>sessions and keys")]
    S1 & S2 & S3 --> C[("Redis cache")]
    S1 & S2 & S3 --> RT{"Shard router"}
    S1 & S2 & S3 --> CB{"Circuit breaker"}
    CB --> RS["Restaurant service"]
    RT --> SH1[("Shard 1<br/>primary + replicas")]
    RT --> SH2[("Shard 2<br/>primary + replicas")]
    S1 & S2 & S3 --> Q[["Message queue"]]
    Q --> W["Workers"]
    W --> N["Notifications"]
    M["Monitoring dashboard"] -.-> LB
    M -.-> SH1
    M -.-> Q
```

### Following One Vote Through the System

1. Ben opens the app. Photos and scripts come from the **CDN edge** near him. Live counts and menus come from the
   servers, which ask the **cache** and the **restaurant service**.
2. He taps **Vote**. The request carries an **idempotency key** and passes the **rate limiter**. The **load balancer**
   picks any healthy **stateless server**.
3. The server checks the key in the **shared store**, writes the vote to the **primary of the right shard**, and
   deletes the stale count from the **cache**.
4. It answers Ben in about a fifth of a second. The **replicas** catch up a moment later.
5. When voting ends, one message goes onto the **queue**, and the **workers** send the notifications.
6. The whole time, the **dashboard** is watching.

```{mermaid}
sequenceDiagram
    participant B as Ben
    participant RL as Rate limiter
    participant LB as Load balancer
    participant S as Server
    participant K as Shared store
    participant P as Shard primary
    participant C as Cache
    participant Q as Queue
    B->>RL: Vote + idempotency key
    RL->>LB: Allowed
    LB->>S: Any healthy server
    S->>K: Check key
    S->>P: Write vote
    S->>C: Delete stale count
    S-->>B: OK in about 200 ms
    S->>Q: Voting ended (one message)
```

### Breaking the System on Purpose

| What breaks                          | What saves us                                 |
|--------------------------------------|-----------------------------------------------|
| Server 2 dies.                       | Health checks and redundancy.                 |
| Ben's train enters a tunnel.         | Idempotency key: the vote counts exactly once.|
| The restaurant service slows down.   | Timeout, backoff, and circuit breaker.        |
| The primary database disk fails.     | Failover to a replica.                        |
| A bot floods the app.                | Rate limiter.                                 |

### Five Questions for a Blank Whiteboard

In an interview, start simple, and add each box only when you can say which problem it solves. These five questions
are a good starting point, answered here for Lunch Roulette.

```{note}
The video does not list the five questions word for word. The questions below are a summary based on the concepts in
this document.
```

| # | Question                                               | Lunch Roulette answer                                           |
|---|--------------------------------------------------------|-----------------------------------------------------------------|
| 1 | What does the user do, and how many users are there?   | Vote and view results. Grows from 10 to 1,000,000 users.        |
| 2 | What is the data, and is it mostly reads or writes?    | Votes (many writes) and live counts (many reads).               |
| 3 | Where will it break first as load grows?               | Server, then database, then writes, then faraway users.         |
| 4 | What can happen later, outside the user's wait?        | Notifications, done by a queue and workers.                     |
| 5 | What happens when a part fails or a request repeats?   | Redundancy, retries with idempotency, breakers, and monitoring. |

```{mermaid}
flowchart LR
    Q1["1. Users and actions"] --> Q2["2. Data, reads vs writes"]
    Q2 --> Q3["3. First bottleneck"]
    Q3 --> Q4["4. What can wait"]
    Q4 --> Q5["5. What if it fails"]
```

---

## Summary of Key Ideas

| Concept              | One-line summary                                                                 |
|----------------------|----------------------------------------------------------------------------------|
| Latency, Throughput  | How long one request takes, and how many fit in one second.                      |
| Scale out            | Add more ordinary servers instead of one bigger server.                          |
| Load balancer        | Spreads requests and skips broken servers.                                       |
| Stateless server     | Keeps nothing about a user, so any server can answer anyone.                     |
| Index                | A sorted shortcut that finds rows without reading them all.                      |
| Cache                | Keeps finished answers so the database does not repeat work.                     |
| Replicas             | Copies of the data for more reads and for surviving a crash.                     |
| Shards               | Pieces of the data on different machines for more storage and writes.            |
| Consistent hashing   | A ring rule that moves far less data when shards are added.                      |
| Object storage, CDN  | Big files in a store built for them, served from an edge near the user.          |
| Message queue        | A shared to-do list so slow work happens in the background.                      |
| Idempotency          | Doing something twice has the same effect as doing it once.                      |
| Rate limiting        | Caps how fast each user can send requests (token bucket, error 429).             |
| Timeout, backoff     | Stop waiting, then retry gently with growing waits and jitter.                   |
| Circuit breaker      | Stops calling a broken part and recovers by itself.                              |
| Monitoring           | Watch the four golden signals, logs, traces, and P99 to see trouble early.       |
