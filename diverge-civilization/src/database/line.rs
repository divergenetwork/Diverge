//! The one line every connection to the database's server waits in.

use std::collections::VecDeque;
use std::time::Duration;

use tokio::sync::{mpsc, oneshot};

/// How long after the server was last found full the line is run again
/// with nothing having happened.
const AGAIN: Duration = Duration::from_secs(1);

/// The SQLSTATE of a connection refused for there being too many.
const TOO_MANY: &str = "53300";

/// Where the server refuses a connection for a limit of the database
/// or of the role it names, and not for its own: the `routine` of its
/// error, which no locale translates.
const NOT_THE_SERVERS: [&str; 2] = ["CheckMyDatabase", "InitializeSessionUserId"];

/// How the message of such a refusal begins: what it is told by where
/// the error has no routine, since a proxy before the server may send
/// on the code and the message alone.
const NOT_THE_SERVERS_SAY: [&str; 2] = ["too many connections for database ", "too many connections for role "];

/// Whose connection it is.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Party {
    /// The civilization's own: its records, its logs.
    Own,
    /// One carried for another: a container's, or a client's.
    Proxied,
}

/// Whether the server refused a connection for having no place left,
/// by its error's SQLSTATE and routine, or its message where it has no
/// routine. A database's own limit, or a
/// role's, is refused with the same SQLSTATE and is not that: no
/// place freed elsewhere would let the connection in.
pub fn is_full(code: Option<&str>, routine: Option<&str>, message: &str) -> bool {
    code == Some(TOO_MANY)
        && !match routine {
            Some(routine) => NOT_THE_SERVERS.contains(&routine),
            None => NOT_THE_SERVERS_SAY.iter().any(|begins| message.starts_with(begins)),
        }
}

/// The line: who may try to open a connection to the server, and when.
/// A server has a number of places, and refuses a connection past
/// them; nobody is refused here for that, but waits. The rules:
///
/// 1. **Two queues, one line.** The civilization's own requests all
///    come before the proxied ones, and each queue is first come,
///    first served.
/// 2. **A server not known to be full is tried at once**, by any
///    number together.
/// 3. **One found full is tried by the first in the line alone**, and
///    then by the next, as long as each gets in. The first one refused
///    keeps its place, and the trying stops there. The server is full
///    until nobody waits.
/// 4. **Places are kept for the civilization.** The proxied connections,
///    open and opening, are at most what the server takes of the
///    civilization's role, less the `reserved` the civilization's own may
///    come to; and at least one. At that many the next proxied waits,
///    and tries nothing.
/// 5. **How many the server takes is what it last said**, to a
///    connection of the civilization's own as it opened. It changes only as
///    the server restarts, which ends every connection.
/// 6. **The line is run** on every request, whenever a connection
///    closes, and every second while the server is full: a server
///    frees a place a moment after the connection is closed, and
///    frees others that were never this line's.
/// 7. **Nobody is given up on.** One that stops waiting, by dropping
///    the future, has left the line; one that drops its [`Turn`] let it
///    pass.
///
/// One task holds the whole of it, and ends with the last that could
/// speak to it.
#[derive(Debug, Clone)]
pub struct Line {
    said: mpsc::UnboundedSender<Said>,
}

/// What the line's task is told.
#[derive(Debug)]
enum Said {
    /// Somebody asks for a turn.
    Joined(Party, oneshot::Sender<Turn>),
    /// A turn came to a connection.
    Opened,
    /// A turn found the server full: its number, and where its next
    /// goes.
    Refused(Party, u64, oneshot::Sender<Turn>),
    /// A turn came to nothing, and not for the server being full.
    Passed(Party),
    /// A connection is closed.
    Closed(Party),
    /// How many connections the server takes.
    Takes(u32),
}

/// Leave to try once to open a connection: ended by [`opened`](Turn::opened)
/// or [`refused`](Turn::refused), or dropped, which is a try that
/// failed for another reason.
#[derive(Debug)]
pub struct Turn {
    party: Party,
    number: u64,
    /// `None` once it is ended.
    said: Option<mpsc::UnboundedSender<Said>>,
}

/// A connection's place on the server: kept as long as the connection,
/// and dropped after it.
#[derive(Debug)]
pub struct Place {
    party: Party,
    said: mpsc::UnboundedSender<Said>,
}

impl Line {
    /// A line with nobody in it, which keeps `reserved` places for the
    /// civilization's own connections.
    pub fn new(reserved: u32) -> Line {
        let (said, hears) = mpsc::unbounded_channel();
        tokio::spawn(Keeper::new(reserved, said.downgrade()).run(hears));
        Line { said }
    }

    /// Wait for a turn.
    pub async fn turn(&self, party: Party) -> Turn {
        let (turn, comes) = oneshot::channel();
        wait(&self.said, Said::Joined(party, turn), comes).await
    }

    /// The server said how many connections it takes of a role that is
    /// given no place it reserves.
    pub fn takes(&self, connections: u32) {
        let _ = self.said.send(Said::Takes(connections));
    }
}

/// Say it, and wait for the turn it asks for. The task outlives every
/// sender, and drops no one waiting.
async fn wait(said: &mpsc::UnboundedSender<Said>, saying: Said, comes: oneshot::Receiver<Turn>) -> Turn {
    let _ = said.send(saying);
    match comes.await {
        Ok(turn) => turn,
        // The runtime is ending, and takes this task with it.
        Err(_) => std::future::pending().await,
    }
}

impl Turn {
    /// The connection is open, and this is its place.
    pub fn opened(mut self) -> Place {
        let party = self.party;
        let said = self.said.take().expect("a turn is ended once");
        let _ = said.send(Said::Opened);
        Place { party, said }
    }

    /// The server is full, by [`is_full`]: wait for the next turn,
    /// where this one was in the line.
    pub async fn refused(mut self) -> Turn {
        let said = self.said.take().expect("a turn is ended once");
        let (turn, comes) = oneshot::channel();
        wait(&said, Said::Refused(self.party, self.number, turn), comes).await
    }
}

impl Drop for Turn {
    fn drop(&mut self) {
        if let Some(said) = self.said.take() {
            let _ = said.send(Said::Passed(self.party));
        }
    }
}

impl Drop for Place {
    fn drop(&mut self) {
        let _ = self.said.send(Said::Closed(self.party));
    }
}

/// One waiting: its number, and where its turn goes.
type Waiter = (u64, oneshot::Sender<Turn>);

/// The line's task.
struct Keeper {
    /// For the turns it gives; weak, so that it does not keep itself.
    said: mpsc::WeakUnboundedSender<Said>,
    /// Rule 4's.
    reserved: u32,
    /// Rule 5's: `None` until the server has said.
    takes: Option<u32>,
    own: VecDeque<Waiter>,
    proxied: VecDeque<Waiter>,
    /// The next number, in the order of asking.
    next: u64,
    /// How many turns are out.
    trying: usize,
    /// How many proxied connections are open or being tried.
    carried: u32,
    /// Rule 3's.
    full: bool,
    /// Something happened while a turn was out, which that turn may
    /// have been too early for.
    missed: bool,
}

impl Keeper {
    fn new(reserved: u32, said: mpsc::WeakUnboundedSender<Said>) -> Keeper {
        Keeper {
            said,
            reserved,
            takes: None,
            own: VecDeque::new(),
            proxied: VecDeque::new(),
            next: 0,
            trying: 0,
            carried: 0,
            full: false,
            missed: false,
        }
    }

    async fn run(mut self, mut hears: mpsc::UnboundedReceiver<Said>) {
        loop {
            tokio::select! {
                heard = hears.recv() => match heard {
                    Some(said) => self.hear(said),
                    None => return,
                },
                () = tokio::time::sleep(AGAIN), if self.full => self.advance(),
            }
        }
    }

    fn hear(&mut self, said: Said) {
        match said {
            Said::Joined(party, turn) => {
                let number = self.next;
                self.next += 1;
                self.queue(party).push_back((number, turn));
                self.happened();
            }
            Said::Opened => {
                self.trying -= 1;
                self.advance();
            }
            Said::Refused(party, number, turn) => {
                self.ended(party);
                self.full = true;
                let queue = self.queue(party);
                let at = queue.partition_point(|(other, _)| *other < number);
                queue.insert(at, (number, turn));
                if self.missed {
                    self.advance();
                }
            }
            Said::Passed(party) => {
                self.ended(party);
                self.advance();
            }
            Said::Closed(party) => {
                if party == Party::Proxied {
                    self.carried -= 1;
                }
                self.happened();
            }
            Said::Takes(connections) => {
                self.takes = Some(connections);
                self.happened();
            }
        }
    }

    fn queue(&mut self, party: Party) -> &mut VecDeque<Waiter> {
        match party {
            Party::Own => &mut self.own,
            Party::Proxied => &mut self.proxied,
        }
    }

    /// A turn is ended with no connection.
    fn ended(&mut self, party: Party) {
        self.trying -= 1;
        if party == Party::Proxied {
            self.carried -= 1;
        }
    }

    /// Something happened that the line is run for.
    fn happened(&mut self) {
        self.missed = self.trying > 0;
        self.advance();
    }

    /// Run the line: give every turn there is to give now.
    fn advance(&mut self) {
        self.own.retain(|(_, turn)| !turn.is_closed());
        self.proxied.retain(|(_, turn)| !turn.is_closed());
        // Rules 2 and 3.
        while !(self.full && self.trying > 0) {
            // Rules 1 and 4.
            let (party, (number, turn)) = if let Some(waiter) = self.own.pop_front() {
                (Party::Own, waiter)
            } else if self.carried < self.carries()
                && let Some(waiter) = self.proxied.pop_front()
            {
                (Party::Proxied, waiter)
            } else {
                break;
            };
            let Some(said) = self.said.upgrade() else {
                return;
            };
            self.trying += 1;
            self.missed = false;
            if party == Party::Proxied {
                self.carried += 1;
            }
            // One that left just now drops the turn, which says so.
            let _ = turn.send(Turn {
                party,
                number,
                said: Some(said),
            });
        }
        if self.trying == 0 && self.own.is_empty() && self.proxied.is_empty() {
            self.full = false;
        }
    }

    /// Rule 4's most.
    fn carries(&self) -> u32 {
        self.takes.map_or(u32::MAX, |takes| takes.saturating_sub(self.reserved).max(1))
    }
}
