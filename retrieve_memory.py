import os
import agentplatform

client = agentplatform.Client(
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location=os.environ["GOOGLE_CLOUD_LOCATION"]
)

query = input("Ask Memory Bank: ")

results = client.memory_banks.memories.retrieve(
    name=os.environ["MEMORY_BANK_NAME"],
    scope={"user_id": "emi"},
    similarity_search_params={
        "search_query": query,
        "top_k": 3
    }
)

for result in results:
    print(result)
