import os
import agentplatform

client = agentplatform.Client(
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location=os.environ["GOOGLE_CLOUD_LOCATION"]
)

memory_bank = client.memory_banks.create()

print("Memory Bank created:")
print(memory_bank.name)
