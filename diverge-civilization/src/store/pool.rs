//! A pool of the civilization's own connections, opened through the line.

use std::ops::{Deref, DerefMut};
use std::sync::{Arc, Weak};
use std::time::Duration;

use sqlx::postgres::{PgConnectOptions, PgDatabaseError, PgTransactionManager};
use sqlx::{Connection as _, PgConnection, Row as _};
use sqlx_core::transaction::TransactionManager as _;
use tokio::sync::{Mutex, OwnedSemaphorePermit, Semaphore, watch};
use tokio::time::{Instant, timeout};

use crate::database::{Line, Party, Place, is_full};

/// How long a request waits for one of a pool's connections when all
/// are in use, and how long it tries a database that is down, or
/// starting. What it waits in the line is no part of either.
const PATIENCE: Duration = Duration::from_secs(30);

/// How long a connection is kept with nothing using it.
const IDLE: Duration = Duration::from_secs(10 * 60);

/// How long a connection is kept at all.
const LIFETIME: Duration = Duration::from_secs(30 * 60);

/// How often the connections past their time are looked for.
const SWEEP: Duration = Duration::from_secs(60);

/// The first pause before a database that is down is tried again, each
/// next one twice as long, and the longest.
const PAUSE: Duration = Duration::from_millis(10);
const LONGEST_PAUSE: Duration = Duration::from_secs(6);

/// How long a connection's closing is waited for.
const CLOSING: Duration = Duration::from_secs(5);

/// A number of connections at most, opened as they are asked for. The
/// rules:
///
/// 1. **Every connection is opened in the [`Line`]**, as the
///    civilization's own: a server with no place left is waited for, and
///    for as long as it takes.
/// 2. **A connection is given out whole**: answering, and in no
///    transaction. It is asked before it is given and after it is
///    given back, and what was left running by whoever dropped it is
///    finished first. One that does not answer is closed.
/// 3. **The last given back is the first given**, so that those not
///    needed come to their [`IDLE`].
/// 4. **Each says what the server takes as it opens**, which the line
///    counts by.
#[derive(Debug, Clone)]
pub struct Pool(Arc<Inner>);

#[derive(Debug)]
struct Inner {
    options: PgConnectOptions,
    /// A statement every connection runs as it opens.
    opening: Option<&'static str>,
    line: Line,
    /// As many as the connections there may be.
    permits: Arc<Semaphore>,
    idle: Mutex<Vec<Idle>>,
    closed: watch::Sender<bool>,
}

/// An open connection. The fields drop in order: the place is free
/// once the connection is closed.
#[derive(Debug)]
struct Live {
    conn: PgConnection,
    opened: Instant,
    _place: Place,
}

#[derive(Debug)]
struct Idle {
    live: Live,
    since: Instant,
}

impl Pool {
    /// A pool of at most `connections`, none of them open.
    pub fn new(options: PgConnectOptions, connections: u32, opening: Option<&'static str>, line: Line) -> Pool {
        let inner = Arc::new(Inner {
            options,
            opening,
            line,
            permits: Arc::new(Semaphore::new(connections as usize)),
            idle: Mutex::new(Vec::new()),
            closed: watch::channel(false).0,
        });
        tokio::spawn(sweep(Arc::downgrade(&inner)));
        Pool(inner)
    }

    /// One of the connections, opened if none is idle.
    pub async fn acquire(&self) -> Result<Pooled, sqlx::Error> {
        let mut closed = self.0.closed.subscribe();
        tokio::select! {
            biased;
            _ = closed.wait_for(|closed| *closed) => Err(sqlx::Error::PoolClosed),
            pooled = self.take() => pooled,
        }
    }

    async fn take(&self) -> Result<Pooled, sqlx::Error> {
        let permit = timeout(PATIENCE, Arc::clone(&self.0.permits).acquire_owned())
            .await
            .map_err(|_| sqlx::Error::PoolTimedOut)?
            .map_err(|_| sqlx::Error::PoolClosed)?;
        let mut left = PATIENCE;
        // Rule 3.
        loop {
            let Some(idle) = self.0.idle.lock().await.pop() else {
                break;
            };
            let mut live = idle.live;
            if live.opened.elapsed() >= LIFETIME {
                close(live).await;
                continue;
            }
            // Rule 2.
            let asked = Instant::now();
            match timeout(left, live.conn.ping()).await {
                Ok(Ok(())) => return Ok(self.pooled(live, permit)),
                Ok(Err(_)) => left = left.saturating_sub(asked.elapsed()),
                Err(_) => return Err(sqlx::Error::PoolTimedOut),
            }
        }
        let live = self.0.open(left).await?;
        Ok(self.pooled(live, permit))
    }

    fn pooled(&self, live: Live, permit: OwnedSemaphorePermit) -> Pooled {
        Pooled {
            held: Some((live, permit)),
            pool: Arc::clone(&self.0),
            close: false,
        }
    }

    /// A transaction begun on one of the connections.
    pub async fn begin(&self) -> Result<Transaction, sqlx::Error> {
        let mut conn = self.acquire().await?;
        PgTransactionManager::begin(&mut conn, None).await?;
        Ok(Transaction { conn, open: true })
    }

    /// Nothing is given from this call on, and whoever waits is told.
    /// The idle connections are closed, and those in use as they are
    /// given back; nothing waits for them.
    pub fn close(&self) {
        self.0.closed.send_replace(true);
        let inner = Arc::clone(&self.0);
        tokio::spawn(async move {
            let idle = std::mem::take(&mut *inner.idle.lock().await);
            futures_util::future::join_all(idle.into_iter().map(|idle| close(idle.live))).await;
        });
    }
}

impl Inner {
    /// Open a connection, rules 1 and 4, a database that is down or
    /// starting tried for `left`.
    async fn open(&self, mut left: Duration) -> Result<Live, sqlx::Error> {
        let mut pause = PAUSE;
        let mut turn = self.line.turn(Party::Own).await;
        loop {
            let began = Instant::now();
            let opened = timeout(left, self.connect()).await;
            left = left.saturating_sub(began.elapsed());
            let error = match opened {
                Ok(Ok((conn, takes))) => {
                    let place = turn.opened();
                    self.line.takes(takes);
                    return Ok(Live {
                        conn,
                        opened: Instant::now(),
                        _place: place,
                    });
                }
                Ok(Err(error)) => error,
                Err(_) => return Err(sqlx::Error::PoolTimedOut),
            };
            if refused_as_full(&error) {
                turn = turn.refused().await;
                continue;
            }
            if !is_passing(&error) {
                return Err(error);
            }
            // Another may have the turn while this one pauses.
            drop(turn);
            if left <= pause {
                return Err(sqlx::Error::PoolTimedOut);
            }
            tokio::time::sleep(pause).await;
            left -= pause;
            pause = (pause * 2).min(LONGEST_PAUSE);
            turn = self.line.turn(Party::Own).await;
        }
    }

    /// Connect, and learn how many connections the server takes of a
    /// role it reserves none for.
    async fn connect(&self) -> Result<(PgConnection, u32), sqlx::Error> {
        let mut conn = PgConnection::connect_with(&self.options).await?;
        if let Some(opening) = self.opening {
            sqlx::query(opening).execute(&mut conn).await?;
        }
        let takes: i32 = sqlx::query(
            "SELECT current_setting('max_connections')::int \
             - current_setting('superuser_reserved_connections')::int \
             - COALESCE(current_setting('reserved_connections', true)::int, 0) AS takes",
        )
        .fetch_one(&mut conn)
        .await?
        .try_get("takes")?;
        Ok((conn, u32::try_from(takes).unwrap_or(0)))
    }
}

/// Whether the error is the server's, for having no place left.
pub fn refused_as_full(error: &sqlx::Error) -> bool {
    let sqlx::Error::Database(error) = error else {
        return false;
    };
    let routine = error.try_downcast_ref::<PgDatabaseError>().and_then(PgDatabaseError::routine);
    is_full(error.code().as_deref(), routine, error.message())
}

/// Whether the error may pass by itself: nothing listening yet, a
/// server starting or stopping, or a limit set on the civilization's role
/// or database.
fn is_passing(error: &sqlx::Error) -> bool {
    match error {
        sqlx::Error::Io(error) => error.kind() == std::io::ErrorKind::ConnectionRefused,
        sqlx::Error::Database(error) => matches!(error.code().as_deref(), Some("57P03" | "53300")),
        _ => false,
    }
}

/// Close a connection, saying so to the server.
async fn close(live: Live) {
    let Live { conn, _place: place, .. } = live;
    let _ = timeout(CLOSING, conn.close()).await;
    drop(place);
}

/// Close every idle connection past its time, as long as there is a
/// pool.
async fn sweep(pool: Weak<Inner>) {
    loop {
        tokio::time::sleep(SWEEP).await;
        let Some(pool) = pool.upgrade() else {
            return;
        };
        let past: Vec<Idle> = pool
            .idle
            .lock()
            .await
            .extract_if(.., |idle| idle.since.elapsed() >= IDLE || idle.live.opened.elapsed() >= LIFETIME)
            .collect();
        futures_util::future::join_all(past.into_iter().map(|idle| close(idle.live))).await;
    }
}

/// One of a pool's connections, given back when it is dropped.
#[derive(Debug)]
pub struct Pooled {
    /// `None` once it is given back.
    held: Option<(Live, OwnedSemaphorePermit)>,
    pool: Arc<Inner>,
    close: bool,
}

impl Pooled {
    /// It is closed when it is dropped, and not given back.
    pub fn close_on_drop(&mut self) {
        self.close = true;
    }
}

impl Deref for Pooled {
    type Target = PgConnection;

    fn deref(&self) -> &PgConnection {
        &self.held.as_ref().expect("held until it is dropped").0.conn
    }
}

impl DerefMut for Pooled {
    fn deref_mut(&mut self) -> &mut PgConnection {
        &mut self.held.as_mut().expect("held until it is dropped").0.conn
    }
}

impl Drop for Pooled {
    fn drop(&mut self) {
        let Some((mut live, permit)) = self.held.take() else {
            return;
        };
        let pool = Arc::clone(&self.pool);
        let closing = self.close;
        tokio::spawn(async move {
            if closing || *pool.closed.borrow() || live.opened.elapsed() >= LIFETIME {
                close(live).await;
            } else if live.conn.ping().await.is_ok() {
                // Rule 2. Under the lock, so that a pool closed
                // meanwhile either finds it here or is seen closed.
                let mut idle = pool.idle.lock().await;
                if *pool.closed.borrow() {
                    drop(idle);
                    close(live).await;
                } else {
                    idle.push(Idle {
                        live,
                        since: Instant::now(),
                    });
                }
            }
            // Once it is where the next finds it, or is gone.
            drop(permit);
        });
    }
}

/// A transaction on one of a pool's connections: dropped uncommitted,
/// it is rolled back before the connection is given to another.
#[derive(Debug)]
pub struct Transaction {
    conn: Pooled,
    open: bool,
}

impl Transaction {
    /// Commit it.
    pub async fn commit(mut self) -> Result<(), sqlx::Error> {
        PgTransactionManager::commit(&mut self.conn).await?;
        self.open = false;
        Ok(())
    }
}

impl Deref for Transaction {
    type Target = PgConnection;

    fn deref(&self) -> &PgConnection {
        &self.conn
    }
}

impl DerefMut for Transaction {
    fn deref_mut(&mut self) -> &mut PgConnection {
        &mut self.conn
    }
}

impl Drop for Transaction {
    fn drop(&mut self) {
        if self.open {
            PgTransactionManager::start_rollback(&mut self.conn);
        }
    }
}
