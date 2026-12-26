#!/usr/bin/env perl
use strict;
use warnings;

my ($mode, $arg1, $arg2) = @ARGV;
$mode //= '';
$arg1 //= '';
$arg2 //= '';

if ($mode eq 'cert') {
    if ($arg1 eq 'internal.trust.local' && $arg2 eq 'ca-internal') {
        print "OK\n";
        exit 0;
    }
    print "DENY\n";
    exit 1;
}
elsif ($mode eq 'sandbox') {
    if ($arg1 eq 'ro' && $arg2 eq 'rootless') {
        print "OK\n";
        exit 0;
    }
    print "DENY\n";
    exit 1;
}
elsif ($mode eq 'mtls') {
    if ($arg1 eq '0600' && $arg2 eq 'verified') {
        print "OK\n";
        exit 0;
    }
    print "DENY\n";
    exit 1;
}
elsif ($mode eq 'rotation') {
    if ($arg1 eq 'TLS1.3' && $arg2 ne 'A1B2C3') {
        print "OK\n";
        exit 0;
    }
    print "DENY\n";
    exit 1;
}

print "ERROR\n";
exit 2;
