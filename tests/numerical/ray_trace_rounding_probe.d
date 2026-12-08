// No color-d or error-d imports. Same coordinates as the first failing ray.
import std.math : sqrt;
import std.stdio : writefln;

pragma(inline, false) T squared(T)(T a, T b)
@safe pure nothrow @nogc { return a*a + b*b; }

T direct(T)(T a, T b)
@safe pure nothrow @nogc { return cast(T)sqrt(a*a + b*b); }

T materialized(T)(T a, T b)
@safe pure nothrow @nogc { return cast(T)sqrt(squared(a,b)); }

void main() {
 float a=-0x1.1f16p-10f, b=-0x1.a9a0bcp-3f;
 const float x=direct(a,b), y=materialized(a,b);
 const double wide=sqrt(cast(double)a*a + cast(double)b*b);
 writefln("direct=%.17g materialized=%.17g wide=%.17g",x,y,wide);
 // Both routes approximate the same magnitude; no exact identity is claimed.
 assert(x > 0 && y > 0);
}
