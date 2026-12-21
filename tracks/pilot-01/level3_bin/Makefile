.POSIX:

CC      ?= cc
CFLAGS  ?= -std=c11 -O0 -Wall -Wextra
TARGET   = meridian_svc

.PHONY: all clean

all: $(TARGET)

$(TARGET): meridian_svc.c
	$(CC) $(CFLAGS) -o $(TARGET) meridian_svc.c

clean:
	rm -f $(TARGET)
