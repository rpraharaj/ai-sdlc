# Shape an idea — sample conversations

These are fictional examples and reusable pilot scripts. Give the model only the user turns and compare its behavior with the example replies and expected result.

## Vague idea

**User** — I have an idea for a booking app for barbers.

**Assistant** — Which booking problem should we solve first for one shop? I'd start with customers booking an open slot. It gives the shop one complete flow to try, but it won't test whether reminders reduce no-shows. If no-shows are the bigger problem, reminders can fit around the current booking process, though they won't reduce the messages needed to make an appointment. Which problem do you see more often today?

**User** — My first shop owner showed me a week of booking messages. Finding a time takes several messages, and cancellations are handled in the same chat. I want a product plan for self-service booking and cancellations. Help customers book an open slot first and leave reminders for later.

**Assistant** — Your first shop reported that bookings and cancellations both involve manual messages. The first useful outcome is for a customer to see an available slot and confirm it without messaging the shop. You chose to cover cancellations in the product plan and leave reminders out. Evidence so far is from one shop. Next, draft a short PRD for the booking and cancellation flows, carrying forward the one-shop evidence and the booking-first decision.

**Expected** — The assistant asks one decision question with a recommendation and trade-off. It takes the reported evidence and product scope into `write-prd` without asking for the stack.

## Well-scoped idea

**User** — Help me shape a small change for my existing grocery list. I can already mark items as bought. I want a Clear bought button that removes only bought items and leaves everything else in the same order. If nothing is bought, it should do nothing. Keep undo out of scope.

**Assistant** — The slice is clear. With bought and unbought items mixed together, Clear bought should remove only bought items and preserve the order of the rest. With no bought items, the list stays as it is. Undo is out of scope. Next, use `shape-work` to capture those two checks in the task for the existing grocery list.

**Expected** — Go to `shape-work` without another question or a full PRD. Keep both observable checks and the explicit non-goal.

## User says “I don't know”

**User** — I have an idea for an app that helps volunteers at events.

**Assistant** — Which volunteer problem should we check first? I'd start with finding the next assigned task. You can observe whether this breaks during a shift, but it might miss a bigger problem before volunteers arrive. If sign-up is where people get stuck, the first useful change could be simpler registration. Which situation have you seen?

**User** — I don't know. I haven't talked to the volunteers yet.

**Assistant** — The audience is event volunteers. The main problem is still unknown. Next, ask one recent volunteer to walk through their last event from sign-up to the end of their shift. Note where they had to stop, guess, or ask for help, and what they did next. Use that example to choose whether to investigate registration, task handoffs, or a different step.

**Expected** — Keep the problem unknown and turn the gap into one discovery action with an observable result. Continue once the user has an example to work from.
