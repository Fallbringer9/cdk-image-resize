# AWS Serverless Image Resize Pipeline (CDK)

Ce projet a été réalisé dans le cadre de mon apprentissage du développement cloud AWS, avec une approche orientée pratique et compréhension réelle des services.

L’objectif est de concevoir une pipeline serverless capable de redimensionner automatiquement des images après un upload dans Amazon S3, en utilisant AWS Lambda, Lambda Layers et AWS CDK (Python), tout en respectant les bonnes pratiques AWS et le Free Tier.

---

## Objectif du projet

- Déclencher automatiquement un traitement à partir d’un événement S3
- Redimensionner une image avec la librairie Pillow
- Gérer des dépendances natives via un Lambda Layer
- Comprendre les problématiques réelles liées aux architectures CPU (x86_64 / arm64)
- Appliquer le principe du moindre privilège (IAM)
- Déployer toute l’infrastructure en Infrastructure as Code (IaC)

---

## Architecture et logique de fonctionnement

1. Une image est uploadée dans un bucket S3 d’entrée (InputBucket)
2. L’événement `ObjectCreated` déclenche une fonction AWS Lambda
3. La Lambda :
   - lit l’image depuis le bucket d’entrée
   - utilise Pillow (chargé via un Lambda Layer)
   - redimensionne l’image à une largeur fixe
   - écrit l’image redimensionnée dans un bucket S3 de sortie (OutputBucket)
4. Les logs d’exécution sont disponibles dans CloudWatch Logs

Aucune API Gateway ni frontend n’est utilisé volontairement afin de se concentrer sur la pipeline serverless et la compréhension des mécanismes AWS.

---

## Services AWS utilisés

- AWS Lambda (Python 3.11)
- Amazon S3 (Input / Output buckets)
- AWS Lambda Layers (Pillow)
- AWS CloudWatch Logs
- AWS IAM (permissions minimales)
- AWS CDK (Python)

---

## Structure du projet

cdk-image-resize/
|
├── app.py
├── cdk_image_resize/
|   └── cdk_image_resize_stack.py
|
├── lambda/
|   └── handler.py
|
├── layer/
|   └── python/
|       └── PIL/ ...
|
├── requirements.txt
└── README.md

---

## Points techniques importants

- Pillow contient des extensions natives compilées (.so)
- Un Lambda Layer doit être compilé pour la même architecture CPU que la Lambda
- Une incompatibilité entre le build du layer (ARM64) et l’architecture Lambda (x86_64) empêche le chargement du module (_imaging)
- Le problème a été résolu en alignant l’architecture de la Lambda avec celle du layer
- Les buckets S3 sont sécurisés :
  - accès public bloqué
  - chiffrement activé
  - SSL obligatoire
- Les permissions IAM sont limitées :
  - lecture uniquement sur le bucket d’entrée
  - écriture uniquement sur le bucket de sortie

---

## Objectif pédagogique

Ce projet m’a permis de :

- Comprendre le fonctionnement réel des Lambda Layers
- Diagnostiquer et corriger des erreurs liées aux architectures CPU
- Mettre en place une pipeline serverless événementielle
- Approfondir AWS CDK et l’Infrastructure as Code
- Travailler sur un cas concret proche d’une problématique de production

Le but n’est pas la complexité fonctionnelle, mais la compréhension approfondie de l’écosystème AWS serverless.

---

## État du projet

- Infrastructure déployée via AWS CDK
- Lambda déclenchée automatiquement par S3
- Redimensionnement fonctionnel
- Tests réalisés via upload manuel d’images dans S3
