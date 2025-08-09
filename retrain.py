#!/usr/bin/env python3
import os, json
import torch
from torch import nn, optim
from torchvision import datasets, transforms, models

APP_ROOT = os.path.dirname(os.path.abspath(__file__))
LABELLED_DIR = os.path.join(APP_ROOT, "labelled")
MODELS_DIR = os.path.join(APP_ROOT, "models")
os.makedirs(MODELS_DIR, exist_ok=True)

CLASSES_JSON = os.path.join(MODELS_DIR, "classes.json")
MODEL_PATH = os.path.join(MODELS_DIR, "model.pth")

transform = transforms.Compose([
    transforms.Resize((224,224)),
    transforms.RandomHorizontalFlip(p=0.5),
    transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.1, hue=0.02),
    transforms.ToTensor(),
])
dataset = datasets.ImageFolder(LABELLED_DIR, transform=transform)
if len(dataset) == 0: raise SystemExit("No labelled images found.")

classes = dataset.classes
with open(CLASSES_JSON,"w") as f: json.dump(classes, f, indent=2)
loader = torch.utils.data.DataLoader(dataset, batch_size=16, shuffle=True, num_workers=0)

model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.IMAGENET1K_V1)
model.classifier[1] = nn.Linear(model.last_channel, len(classes))

criterion = nn.CrossEntropyLoss()
optimizer = optim.Adam(model.parameters(), lr=1e-3)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)

epochs = int(os.environ.get("EPOCHS","3"))
model.train()
for e in range(epochs):
    loss_sum = 0.0
    for xb, yb in loader:
        xb, yb = xb.to(device), yb.to(device)
        optimizer.zero_grad()
        out = model(xb); loss = criterion(out,yb); loss.backward(); optimizer.step()
        loss_sum += loss.item()
    print(f"[retrain] epoch {e+1}/{epochs} loss={loss_sum/len(loader):.4f}")

torch.save(model.state_dict(), MODEL_PATH)
print(f"[retrain] saved {MODEL_PATH}")
print(f"[retrain] classes: {classes}")