import os
import agentplatform

client = agentplatform.Client(
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location=os.environ["GOOGLE_CLOUD_LOCATION"]
)

conversation = """
My name is Emi.
I am a software architect.
My preferred cloud provider is GCP.
I deploy applications using Kubernetes.
I prefer Python for AI development.
"""

events = [
    {
        "content": {
            "role": "user",
            "parts": [{"text": conversation}]
        }
    }
]

client.memory_banks.memories.generate(
    name=os.environ["MEMORY_BANK_NAME"],
    direct_contents_source={"events": events},
    scope={"user_id": "emi"},
    config={"wait_for_completion": True}
)

print("Memory generation completed.")
