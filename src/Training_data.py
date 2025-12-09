# from datasets import load_dataset

# # Load dataset
# # goemo = load_dataset("go_emotions")
# # id2label = goemo["train"].features["labels"].feature.names
# SST2 = load_dataset("sst2")

# import pandas as pd

# df = pd.concat([
#     SST2["train"].to_pandas().assign(split="train"),
#     SST2["validation"].to_pandas().assign(split="validation"),
#     SST2["test"].to_pandas().assign(split="test"),
# ])

# df.to_csv("sst2_full.csv", index=False)


# # # Your mapping system
# # emotion_to_sublabel = {
# #     "joy": "approval",
# #     "gratitude": "approval",
# #     "admiration": "approval",
# #     "love": "approval",
# #     "optimism": "approval",

# #     "confusion": "mixed",
# #     "curiosity": "mixed",

# #     "disappointment": "disapproval",
# #     "disgust": "disapproval",
# #     "anger": "disapproval",

# #     "sadness": "concern",
# #     "fear": "concern",

# #     "neutral": "neutral"
# # }

# # def map_emotions_to_sublabels(example):
# #     # Convert emotion IDs to names
# #     emotion_names = [id2label[i] for i in example["labels"]]

# #     # Pick main emotion
# #     main_emotion = emotion_names[0] if emotion_names else "neutral"

# #     # Map to sublabel
# #     example["sub_label"] = emotion_to_sublabel.get(main_emotion, "neutral")

# #     return example

# # # Apply mapping
# # mapped_ds = goemo["train"].map(map_emotions_to_sublabels)
# # mapped_ds.to_csv("mapped.csv",index=False)
