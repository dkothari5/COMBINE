# The percentage each category contributes to the overall rating
WEIGHTS = {
    "speed": 0.20,
    "agility": 0.20,
    "strength": 0.20,
    "jump": 0.15,
    "stamina": 0.20,
    "injury": 0.05
}


def calculate_rating(value, minimum, maximum, reverse=False):
    """Converts an athletic measurement into a rating from 1-100."""

    # For measurements where a lower value is better,
    # such as running times and number of injuries
    if reverse:
        rating = 1 + 99 * (maximum - value) / (maximum - minimum)

    # For measurements where a higher value is better,
    # such as weight lifted and vertical jump height
    else:
        rating = 1 + 99 * (value - minimum) / (maximum - minimum)

    # Ensures that the rating is never below 1 or above 100
    return max(1, min(100, rating))


def speed_rating(dash_40, dash_10, top_speed):
    """Calculates the user's speed rating."""

    # Converts each speed measurement into an individual rating
    rating_40 = calculate_rating(dash_40, 4.2, 7.0, True)
    rating_10 = calculate_rating(dash_10, 1.4, 2.5, True)
    rating_top = calculate_rating(top_speed, 10, 24)

    # The 40-yard dash contributes 40%, while the other
    # two measurements contribute 30% each
    return round(
        rating_40 * 0.40 +
        rating_10 * 0.30 +
        rating_top * 0.30
    )


def agility_rating(shuttle_time):
    """Calculates the user's agility rating."""

    # A faster 5-10-5 shuttle time produces a higher rating
    return round(
        calculate_rating(shuttle_time, 3.8, 6.5, True)
    )


def strength_rating(deadlift, pull_ups, bench_press, squat, body_weight):
    """Calculates the user's strength relative to their body weight."""

    # Prevents division by zero
    if body_weight <= 0:
        raise ValueError("Body weight must be positive")

    # Divides lifting measurements by body weight
    # to account for differences in athlete size
    rating_deadlift = calculate_rating(
        deadlift / body_weight, 0.5, 3.0
    )

    rating_pull_ups = calculate_rating(
        pull_ups, 0, 30
    )

    rating_bench = calculate_rating(
        bench_press / body_weight, 0.25, 2.0
    )

    rating_squat = calculate_rating(
        squat / body_weight, 0.5, 2.5
    )

    # Each strength measurement contributes equally
    return round(
        (rating_deadlift + rating_pull_ups +
         rating_bench + rating_squat) / 4
    )


def jump_rating(running_vertical_jump, countermovement_jump):
    """Calculates the user's jumping ability."""

    # Converts both jump measurements into ratings
    rating_running = calculate_rating(
        running_vertical_jump, 10, 45
    )

    rating_countermovement = calculate_rating(
        countermovement_jump, 8, 40
    )

    # Both jump measurements contribute equally
    return round(
        (rating_running + rating_countermovement) / 2
    )


def stamina_rating(mile_time):
    """Calculates the user's stamina rating."""

    # Mile time is stored in seconds
    # A 4-minute mile earns 100 and a 12-minute mile earns 1
    return round(
        calculate_rating(mile_time, 240, 720, True)
    )


def injury_rating(significant_injuries):
    """Calculates a game-style injury history rating."""

    # Fewer significant injuries result in a higher rating
    return round(
        calculate_rating(significant_injuries, 0, 10, True)
    )


def overall_rating(speed, agility, strength, jump, stamina, injury):
    """Calculates the overall meta score using all six categories."""

    # Multiplies each category rating by its corresponding weight
    return round(
        speed * WEIGHTS["speed"] +
        agility * WEIGHTS["agility"] +
        strength * WEIGHTS["strength"] +
        jump * WEIGHTS["jump"] +
        stamina * WEIGHTS["stamina"] +
        injury * WEIGHTS["injury"]
    )