//! The plane: where the buildings are, and what a position means.
//!
//! Everything here is arithmetic on the arguments. Nothing in it
//! reaches the daemon or the database: a position becomes state only
//! when [`tags`](crate::tags) puts the tag on, and the daemon's record
//! is the one that counts.

use std::sync::OnceLock;

use crate::arguments::{Arguments, Attendant, Building};

/// The plane this container was registered with: one, for its life.
static PLANE: OnceLock<Plane> = OnceLock::new();

/// The plane, if this container has been registered.
pub fn plane() -> Option<&'static Plane> {
    PLANE.get()
}

/// Why a plane was not registered.
#[derive(Debug, Clone, PartialEq)]
pub enum RegisterError {
    /// The arguments are not a plane, in the words the validation
    /// states.
    Invalid(String),
    /// The plane is registered already, and it never changes.
    Already,
}

/// The plane this container was registered with, set once.
pub fn register(arguments: &Arguments) -> Result<&'static Plane, RegisterError> {
    // The arguments are read before the registration is refused: a
    // plane that is not one is `400` whether or not one is registered,
    // and a caller that is told `409` learns nothing about its mistake.
    let plane = Plane::of(arguments).map_err(RegisterError::Invalid)?;
    if PLANE.get().is_some() {
        return Err(RegisterError::Already);
    }
    let _ = PLANE.set(plane);
    Ok(PLANE.get().expect("the plane was just set"))
}

/// The world, read from the arguments: the buildings, and the tags
/// their slugs make.
#[derive(Debug, Clone, PartialEq)]
pub struct Plane {
    /// The buildings, in the order the arguments named them.
    pub buildings: Vec<Building>,
    /// The prefix of every position tag.
    pub tag_prefix: String,
}

impl Plane {
    /// The plane the arguments describe, or why they are not one.
    ///
    /// The rules, in order:
    ///
    /// 1. There is at least one building, and each slug is one name:
    ///    lowercase letters, digits and single `-` between them, at
    ///    most 48 characters, and no two the same. A tag is a string
    ///    the daemon compares and never reads, so the slug is the only
    ///    place the plane's names enter it.
    /// 2. Every box is a box: `min` is at most `max` on both axes.
    /// 3. Every attendant of every building stands inside it, with a
    ///    radius greater than zero, and its name and role are not
    ///    empty. A catalog item's slug is one name as a building's is,
    ///    and its role and endpoint are not empty.
    /// 4. The tag prefix is not empty, and is letters, digits, `-`,
    ///    `_` and `:` only: it is the other half of a tag, and a tag
    ///    that could not be written would be refused later, by the
    ///    daemon, with less said.
    pub fn of(arguments: &Arguments) -> Result<Plane, String> {
        if arguments.buildings.is_empty() {
            return Err("`buildings` names at least one building".to_string());
        }
        let mut seen = std::collections::HashSet::new();
        for building in &arguments.buildings {
            if !is_name(&building.slug) {
                return Err(format!("{:?} is not a slug: lowercase letters, digits and single `-` between them, at most 48 characters", building.slug));
            }
            if !seen.insert(building.slug.clone()) {
                return Err(format!("{:?} names two buildings: a slug is one building's", building.slug));
            }
            for (axis, (low, high)) in [(0, (building.min[0], building.max[0])), (1, (building.min[1], building.max[1]))] {
                if !low.is_finite() || !high.is_finite() || low > high {
                    return Err(format!("building {:?} is not a box on axis {axis}: min is greater than max, or not a number", building.slug));
                }
            }
            for attendant in &building.attendants {
                if !building.contains(attendant.at[0], attendant.at[1]) {
                    return Err(format!("attendant {:?} of {:?} stands outside it", attendant.name, building.slug));
                }
                if !(attendant.radius.is_finite() && attendant.radius > 0.0) {
                    return Err(format!("attendant {:?} of {:?} has no radius", attendant.name, building.slug));
                }
                if attendant.name.trim().is_empty() || attendant.role.trim().is_empty() {
                    return Err(format!("an attendant of {:?} has no name or no role", building.slug));
                }
                for item in &attendant.catalog {
                    if !is_name(&item.slug) {
                        return Err(format!("catalog item {:?} is not a slug", item.slug));
                    }
                    if item.role.trim().is_empty() || item.endpoint.trim().is_empty() {
                        return Err(format!("catalog item {:?} has no role or no endpoint", item.slug));
                    }
                }
            }
        }
        let prefix = arguments.tag_prefix.as_str();
        if prefix.is_empty() || !prefix.chars().all(|c| c.is_ascii_alphanumeric() || matches!(c, '-' | '_' | ':')) {
            return Err(format!("{prefix:?} is not a tag prefix: letters, digits, `-`, `_` and `:` only, and not empty"));
        }
        Ok(Plane { buildings: arguments.buildings.clone(), tag_prefix: prefix.to_string() })
    }

    /// The building with this slug, if there is one.
    pub fn building(&self, slug: &str) -> Option<&Building> {
        self.buildings.iter().find(|building| building.slug == slug)
    }

    /// Every slug, in the order the arguments named them.
    pub fn slugs(&self) -> Vec<String> {
        self.buildings.iter().map(|building| building.slug.clone()).collect()
    }

    /// The building a point belongs to: the smallest that contains it,
    /// so a zone inside a zone wins over the one around it. `None` in
    /// the open world between buildings.
    pub fn containing(&self, x: f64, y: f64) -> Option<&Building> {
        self.buildings
            .iter()
            .filter(|building| building.contains(x, y))
            .min_by(|a, b| a.area().total_cmp(&b.area()))
    }

    /// Where a caller entering a building stands: at its attendant
    /// nearest the building's middle, or the middle itself where none
    /// stands there.
    pub fn landing(&self, building: &Building) -> [f64; 2] {
        let middle = building.middle();
        let Some(nearest) = building.attendants.iter().min_by(|a, b| {
            let (a, b) = (distance(a.at, middle), distance(b.at, middle));
            a.total_cmp(&b)
        }) else {
            return middle;
        };
        clamp(nearest.at, building)
    }

    /// The tag a building's slug makes.
    pub fn tag(&self, slug: &str) -> String {
        format!("{}{slug}", self.tag_prefix)
    }

    /// Every tag the plane may put on or take off, sorted: what this
    /// tool declares, at its registration, as the whole of the tags it
    /// may touch.
    pub fn tags(&self) -> Vec<String> {
        let mut tags: Vec<String> = self.buildings.iter().map(|building| self.tag(&building.slug)).collect();
        tags.sort();
        tags
    }

    /// The attendants within their own radius of a point, in building
    /// order, each with the building it stands in.
    pub fn attendants_near(&self, x: f64, y: f64) -> Vec<(&Building, &Attendant)> {
        let mut near = Vec::new();
        for building in &self.buildings {
            for attendant in &building.attendants {
                if distance(attendant.at, [x, y]) <= attendant.radius {
                    near.push((building, attendant));
                }
            }
        }
        near
    }
}

impl Building {
    /// Whether a point is inside the box, boundary included.
    pub fn contains(&self, x: f64, y: f64) -> bool {
        x >= self.min[0] && x <= self.max[0] && y >= self.min[1] && y <= self.max[1]
    }

    /// The box's area: what "the smallest building containing a point"
    /// is measured by.
    pub fn area(&self) -> f64 {
        (self.max[0] - self.min[0]).max(0.0) * (self.max[1] - self.min[1]).max(0.0)
    }

    /// The middle of the box.
    pub fn middle(&self) -> [f64; 2] {
        [(self.min[0] + self.max[0]) / 2.0, (self.min[1] + self.max[1]) / 2.0]
    }
}

/// A point brought inside a box: a move may name a point in the open
/// world, and a caller that enters stands in the building.
pub fn clamp(point: [f64; 2], building: &Building) -> [f64; 2] {
    [point[0].clamp(building.min[0], building.max[0]), point[1].clamp(building.min[1], building.max[1])]
}

/// The distance between two points.
pub fn distance(a: [f64; 2], b: [f64; 2]) -> f64 {
    let (dx, dy) = (a[0] - b[0], a[1] - b[1]);
    (dx * dx + dy * dy).sqrt()
}

/// Whether a string is one name: lowercase letters, digits and single
/// `-` between them, at most 48 characters.
pub fn is_name(name: &str) -> bool {
    !name.is_empty()
        && name.len() <= 48
        && name.chars().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '-')
        && !name.starts_with('-')
        && !name.ends_with('-')
        && !name.contains("--")
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::arguments::{Arguments, Attendant, Building, ServiceKind};

    fn building(slug: &str, min: [f64; 2], max: [f64; 2]) -> Building {
        Building { slug: slug.to_string(), kind: ServiceKind::InferenceGateway, min, max, attendants: Vec::new() }
    }

    fn arguments(buildings: Vec<Building>) -> Arguments {
        Arguments { buildings, tag_prefix: "at:".to_string() }
    }

    #[test]
    fn a_box_contains_its_boundary_and_nothing_beyond_it() {
        let boxed = building("a", [0.0, 0.0], [10.0, 10.0]);
        assert!(boxed.contains(0.0, 0.0));
        assert!(boxed.contains(10.0, 10.0));
        assert!(!boxed.contains(10.0001, 5.0));
        assert!(!boxed.contains(-0.0001, 5.0));
    }

    #[test]
    fn the_smallest_containing_building_wins() {
        let outer = building("outer", [0.0, 0.0], [100.0, 100.0]);
        let inner = building("inner", [40.0, 40.0], [60.0, 60.0]);
        let plane = Plane::of(&arguments(vec![outer, inner])).expect("a plane");
        assert_eq!(plane.containing(50.0, 50.0).map(|b| b.slug.as_str()), Some("inner"));
        assert_eq!(plane.containing(10.0, 10.0).map(|b| b.slug.as_str()), Some("outer"));
        assert_eq!(plane.containing(200.0, 200.0).map(|b| b.slug.as_str()), None);
    }

    #[test]
    fn entering_lands_on_the_attendant_nearest_the_middle() {
        let mut boxed = building("a", [0.0, 0.0], [100.0, 100.0]);
        boxed.attendants.push(Attendant { name: "far".into(), role: "observer".into(), at: [5.0, 5.0], radius: 10.0, catalog: Vec::new() });
        boxed.attendants.push(Attendant { name: "near".into(), role: "agent".into(), at: [55.0, 5.0], radius: 10.0, catalog: Vec::new() });
        let plane = Plane::of(&arguments(vec![boxed])).expect("a plane");
        assert_eq!(plane.landing(&plane.buildings[0]), [55.0, 5.0]);
    }

    #[test]
    fn a_building_with_no_attendant_lands_in_the_middle() {
        let plane = Plane::of(&arguments(vec![building("a", [0.0, 0.0], [100.0, 50.0])])).expect("a plane");
        assert_eq!(plane.landing(&plane.buildings[0]), [50.0, 25.0]);
    }

    #[test]
    fn tags_are_the_prefix_and_every_slug() {
        let plane = Plane::of(&arguments(vec![building("b", [0.0, 0.0], [1.0, 1.0]), building("a", [0.0, 0.0], [1.0, 1.0])])).expect("a plane");
        assert_eq!(plane.tags(), vec!["at:a".to_string(), "at:b".to_string()]);
    }

    #[test]
    fn a_plane_refuses_a_bad_slug_a_bad_box_and_a_bad_prefix() {
        assert!(Plane::of(&arguments(vec![building("Not A Slug", [0.0, 0.0], [1.0, 1.0])])).is_err());
        assert!(Plane::of(&arguments(vec![building("a", [2.0, 0.0], [1.0, 1.0])])).is_err());
        assert!(Plane::of(&arguments(Vec::new())).is_err());
        let mut bad_prefix = arguments(vec![building("a", [0.0, 0.0], [1.0, 1.0])]);
        bad_prefix.tag_prefix = "at: ".to_string();
        assert!(Plane::of(&bad_prefix).is_err());
    }

    #[test]
    fn a_plane_refuses_two_buildings_of_one_slug() {
        assert!(Plane::of(&arguments(vec![building("a", [0.0, 0.0], [1.0, 1.0]), building("a", [0.0, 0.0], [1.0, 1.0])])).is_err());
    }

    #[test]
    fn an_attendant_outside_its_building_is_refused() {
        let mut boxed = building("a", [0.0, 0.0], [10.0, 10.0]);
        boxed.attendants.push(Attendant { name: "gone".into(), role: "observer".into(), at: [50.0, 50.0], radius: 1.0, catalog: Vec::new() });
        assert!(Plane::of(&arguments(vec![boxed])).is_err());
    }

    #[test]
    fn attendants_are_near_only_within_their_radius() {
        let mut boxed = building("a", [0.0, 0.0], [100.0, 100.0]);
        boxed.attendants.push(Attendant { name: "near".into(), role: "agent".into(), at: [10.0, 10.0], radius: 5.0, catalog: Vec::new() });
        let plane = Plane::of(&arguments(vec![boxed])).expect("a plane");
        assert_eq!(plane.attendants_near(12.0, 12.0).len(), 1);
        assert_eq!(plane.attendants_near(50.0, 50.0).len(), 0);
    }

    #[test]
    fn names_are_letters_digits_and_single_hyphens() {
        assert!(is_name("nexus-inference-alpha"));
        assert!(!is_name("Nexus"));
        assert!(!is_name("-a"));
        assert!(!is_name("a--b"));
        assert!(!is_name(""));
    }
}
