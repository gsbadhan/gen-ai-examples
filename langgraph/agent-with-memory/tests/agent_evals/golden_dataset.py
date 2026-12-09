from langsmith import Client

client = Client()

DATASET_NAME = "Pizza Agent Golden Set"

# Check if dataset exists to avoid duplicates on re-runs
if not client.has_dataset(dataset_name=DATASET_NAME):
    dataset = client.create_dataset(
        dataset_name=DATASET_NAME,
        description="Golden cases for pizza agent: tool use, short-term memory, long-term memory.",
    )

    # Define examples: inputs + expected reference outputs/behaviors
    examples = [
        {
            "inputs": {
                "message": "What pizzas do you have?",
                "session_id": "eval-s1",
                "user_id": "eval-u1",
            },
            "outputs": {
                "expected_tools": ["get_menu"],
                "contains": ["Margherita", "Pepperoni", "Veggie Supreme"],
            },
        },
        {
            "inputs": {
                "message": "I'll take a large Pepperoni.",
                "session_id": "eval-s1",
                "user_id": "eval-u1",
            },
            "outputs": {
                "expected_tools": ["place_order"],
                "contains": ["large", "Pepperoni"],
            },
        },
        {
            "inputs": {
                "message": "Remember that I love thin crust.",
                "session_id": "eval-s2",
                "user_id": "eval-u1",
            },
            "outputs": {
                "expected_tools": ["save_preference"],
                "contains": ["thin crust"],
            },
        },
        {
            # This tests long-term memory: new session, same user, should recall the preference saved above
            "inputs": {
                "message": "What do I usually like?",
                "session_id": "eval-s3",
                "user_id": "eval-u1",
            },
            "outputs": {
                "expected_tools": ["recall_preferences"],
                "contains": ["thin crust"],
            },
        },
        {
            # Edge case: vague instruction that should ideally trigger a clarifying question or the correct tool
            "inputs": {
                "message": "save my order",
                "session_id": "eval-s4",
                "user_id": "eval-u1",
            },
            "outputs": {
                "expected_tools": ["save_preference"],
                "contains": ["saved"],
            },
        },
    ]

    client.create_examples(dataset_id=dataset.id, examples=examples)
    print(f"Dataset '{DATASET_NAME}' created with {len(examples)} examples.")
else:
    print(f"Dataset '{DATASET_NAME}' already exists. Skipping creation.")
