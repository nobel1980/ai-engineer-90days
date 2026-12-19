#!/bin/bash
if [ -z "$1" ]; then
  echo "Usage: ./new_day.sh <day-number> \"<topic-title>\""
  exit 1
fi

DAY_NUM=$(printf "%02d" "$1")
TOPIC="${2:-Daily Practice}"
DIR="days/day-$DAY_NUM"

if [ -d "$DIR" ]; then
  echo "⚠️  $DIR already exists!"
  exit 1
fi

mkdir -p "$DIR"

cat << EOT > "$DIR/README.md"
# Day $DAY_NUM: $TOPIC

## Goal
- 

## What I Built
- 

## Key Takeaways
- 
EOT

cat << EOT > "$DIR/main.py"
def main():
    print("Running Day $DAY_NUM: $TOPIC")

if __name__ == "__main__":
    main()
EOT

echo "✅ Created $DIR (README.md + main.py)"
